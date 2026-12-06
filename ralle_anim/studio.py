"""Local production runner: frames, audio mix and MP4 export."""
from __future__ import annotations

import concurrent.futures
import json
import multiprocessing
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Callable

from .config import FONT, FPS, PRODUCTIONS, ROOT, ensure_dirs
from .errors import ProductionError, ProjectError
from .project import Project, load_project
from .renderer import render_frame


def ffmpeg_bin() -> str:
    path = shutil.which("ffmpeg")
    if path:
        return path
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise ProductionError(
            "ffmpeg is required. Install it with: sudo apt install ffmpeg"
        ) from exc


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    result = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        tail = "\n".join(result.stderr.strip().splitlines()[-12:])
        raise ProductionError(f"Command failed:\n{' '.join(cmd)}\n{tail}")


def mix_audio(project: Project, output: Path | None = None) -> Path:
    output = output or (project.base / "audio" / "mix.wav")
    output.parent.mkdir(parents=True, exist_ok=True)
    voice = project.path(project.voice) if project.voice else None
    music = project.path(project.music) if project.music else None
    if voice and not Path(voice).is_file():
        raise ProductionError(f"Voice file missing: {voice}")
    if music and not Path(music).is_file():
        raise ProductionError(f"Music file missing: {music}")
    if not voice and not music:
        raise ProductionError("No voice and no music. Add at least one audio file.")

    cmd = [ffmpeg_bin(), "-y"]
    filters: list[str] = []
    inputs: list[str] = []
    labels: list[str] = []
    if voice:
        cmd += ["-i", str(voice)]
        filters.append(f"[0:a]volume={project.voice_gain:.3f},highpass=f=70,lowpass=f=12000,"
                       "acompressor=threshold=-18dB:ratio=3:attack=8:release=180[voice]")
        labels.append("[voice]")
    if music:
        cmd += ["-i", str(music)]
        index = 1 if voice else 0
        filters.append(f"[{index}:a]volume={project.music_gain:.3f},highpass=f=45,"
                       "lowpass=f=16000,afade=t=in:st=0:d=0.6[music]")
        labels.append("[music]")
    if len(labels) > 1:
        filters.append("".join(labels) + f"amix=inputs={len(labels)}:duration=longest:dropout_transition=1,"
                       "loudnorm=I=-15:TP=-1.5:LRA=9[mix]")
        out_label = "[mix]"
    else:
        out_label = labels[0]
    cmd += ["-filter_complex", ";".join(filters), "-map", out_label, "-t", f"{project.duration:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(output)]
    _run(cmd)
    return output


_WORKER_PROJECT: Project | None = None


def _init_render_worker(project_path: str) -> None:
    global _WORKER_PROJECT
    _WORKER_PROJECT = load_project(project_path)


def _render_one(args: tuple[int, float, str]) -> int:
    index, t, filename = args
    assert _WORKER_PROJECT is not None
    render_frame(_WORKER_PROJECT, t).save(filename)
    return index


def render_video(project_or_path: Project | str | Path, output: str | Path | None = None,
                 progress: Callable[[float, str], None] | None = None,
                 limit: int | None = None, workers: int | None = None) -> Path:
    project = project_or_path if isinstance(project_or_path, Project) else load_project(project_or_path)
    output = Path(output) if output else project.base / "final.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)
    frames_dir = project.base / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    total = max(1, round(project.duration * project.fps))
    if limit:
        total = min(total, limit)
    started = time.time()
    workers = workers if workers is not None else min(4, os.cpu_count() or 1)
    workers = max(1, workers)
    jobs = [(i, i / project.fps, str(frames_dir / f"frame_{i:05d}.png")) for i in range(total)]
    if workers > 1 and total >= 24:
        context = multiprocessing.get_context("fork")
        done = 0
        with concurrent.futures.ProcessPoolExecutor(
                max_workers=workers, mp_context=context,
                initializer=_init_render_worker, initargs=(str(project.base),)) as pool:
            futures = [pool.submit(_render_one, job) for job in jobs]
            for future in concurrent.futures.as_completed(futures):
                future.result()


                done += 1
                if progress:
                    progress(done / total, f"Frame {done}/{total} ({workers} Kerne)")
    else:
        _init_render_worker(str(project.base))
        for done, job in enumerate(jobs, 1):
            _render_one(job)
            if progress:
                progress(done / total, f"Frame {done}/{total}")

    mix = mix_audio(project)
    cmd = [
        ffmpeg_bin(), "-y", "-framerate", str(project.fps),
        "-i", str(frames_dir / "frame_%05d.png"),
        "-i", str(mix),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "23", "-maxrate", "14M", "-bufsize", "24M",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{project.duration:.3f}", "-movflags", "+faststart", str(output),
    ]
    _run(cmd)
    if progress:
        progress(1.0, f"MP4 fertig ({time.time() - started:.1f}s)")
    return output


def _branding_paths(project: Project) -> tuple[Path | None, Path | None]:
    key = "9x16" if project.size[0] < project.size[1] else "16x9"
    intro = ROOT / "assets" / "intro" / f"intro-{key}-v7.mp4"
    outro = ROOT / "assets" / "intro" / f"outro-{key}-v7.mp4"
    return (intro if intro.is_file() else None, outro if outro.is_file() else None)


def assemble_branded(project: Project, main_video: Path,
                     output: Path | None = None) -> Path | None:
    intro, outro = _branding_paths(project)
    if not intro or not outro:
        return None
    output = output or project.base / "final-branded.mp4"
    w, h = project.size
    template = (
        "[{i}:v]fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
        "pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}];"
        "[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]"
    )
    filters = [template.format(i=i, fps=project.fps, w=w, h=h) for i in range(3)]
    filters.append("[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
    cmd = [
        ffmpeg_bin(), "-y", "-i", str(intro), "-i", str(main_video), "-i", str(outro),
        "-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "22",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output),
    ]
    _run(cmd)
    return output


def thumbnail(project_or_path: Project | str | Path, output: str | Path | None = None) -> Path:
    project = project_or_path if isinstance(project_or_path, Project) else load_project(project_or_path)
    output = Path(output) if output else project.base / "thumbnail.jpg"
    frame = render_frame(project, min(project.duration * 0.35, 2.0))
    frame.save(output, quality=92)
    return output


def produce(project_or_path: Project | str | Path,
            progress: Callable[[float, str], None] | None = None) -> dict:
    project = project_or_path if isinstance(project_or_path, Project) else load_project(project_or_path)
    video = render_video(project, progress=progress)
    thumb = thumbnail(project)
    branded = assemble_branded(project, video)
    info = {
        "id": project.id,
        "title": project.title,
        "video": str(video.relative_to(ROOT)) if video.is_relative_to(ROOT) else str(video),
        "thumbnail": str(thumb.relative_to(ROOT)) if thumb.is_relative_to(ROOT) else str(thumb),
        "duration": project.duration,
        "size": list(project.size),
        "fps": project.fps,
        "width": project.size[0],
        "height": project.size[1],
        "audio": "local mix (voice + music)" if project.voice and project.music else "local mix",
        "branded": (str(branded.relative_to(ROOT)) if branded and branded.is_relative_to(ROOT)
                    else str(branded) if branded else None),
    }
    (project.base / "production.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def environment_status() -> dict:
    try:
        binary = ffmpeg_bin()
    except Exception:
        binary = None
    status = {"ffmpeg": binary, "font": str(FONT), "font_exists": FONT.is_file()}
    try:
        result = subprocess.run([ffmpeg_bin(), "-version"], capture_output=True, text=True)
        status["ffmpeg_version"] = result.stdout.splitlines()[0] if result.stdout else "unknown"
    except Exception as exc:  # pragma: no cover - diagnostic path
        status["ffmpeg_error"] = str(exc)
    return status
