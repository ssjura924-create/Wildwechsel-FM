"""Small local web studio for iPhone use.

Standard library only. No cloud, no paid API. Bind to 0.0.0.0 so a phone on the
same network (or a hosted work URL) can reach it.
"""
from __future__ import annotations

import io
import json
import mimetypes
import shutil
import re
import threading
import time
import traceback
import unicodedata
import uuid
from dataclasses import dataclass, field
from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from PIL import Image, ImageOps

from . import couch_export, couch_scene, rig_episode, tv_portal
from .config import ASPECTS, PRODUCTIONS, ROOT, ensure_dirs
from .errors import ProjectError, RalleStudioError
from .project import (
    Expression,
    Gesture,
    MouthCue,
    Project,
    Shot,
    default_layer_project,
    default_lipsync_project,
    default_test_project,
    load_project,
)
from .renderer import render_preview
from .studio import environment_status, produce
from .testassets import make_test_audio

MAX_UPLOAD = 300 * 1024 * 1024
COUCH_ID = "ralle-couch-episode-01"
COUCH_DIR = PRODUCTIONS / COUCH_ID
COUCH_VIDEO = COUCH_DIR / "final.mp4"
COUCH_BRANDED = COUCH_DIR / "final-branded.mp4"
COUCH_THUMB = COUCH_DIR / "thumbnail.jpg"
TV_ID = "ralle-tv-portal"
TV_DIR = PRODUCTIONS / TV_ID
TV_VIDEO = TV_DIR / "final.mp4"
TV_THUMB = TV_DIR / "thumbnail.jpg"
TV_CONTACT = TV_DIR / "contact.jpg"
TV_SRT = TV_DIR / "captions.srt"
TV_TIKTOK = TV_DIR / "final-tiktok.mp4"
TV_YOUTUBE = TV_DIR / "final-youtube.mp4"
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
ACTIVE_LOCK = threading.Lock()
ACTIVE_JOB: str | None = None

CAMERA_PRESETS = {
    "wide": (1.00, 1.08, (0.50, 0.55), 0.0, 0.0),
    "medium": (1.20, 1.30, (0.50, 0.48), -1.5, 4.0),
    "close": (1.52, 1.66, (0.50, 0.39), 2.0, 7.0),
    "closeup": (1.52, 1.66, (0.50, 0.39), 2.0, 7.0),
    "face": (1.52, 1.66, (0.50, 0.39), 2.0, 7.0),
    "low": (1.08, 1.20, (0.50, 0.62), 0.0, 9.0),
    "high": (1.08, 1.20, (0.50, 0.40), 0.0, -9.0),
    "dutch": (1.12, 1.24, (0.50, 0.50), 6.0, 3.0),
    "push-in": (1.00, 1.34, (0.50, 0.50), 0.0, 2.0),
    "truck-left": (1.12, 1.18, (0.42, 0.52), -1.0, 2.0),
    "truck-right": (1.12, 1.18, (0.58, 0.52), 1.0, 2.0),
}


@dataclass
class Upload:
    filename: str
    data: bytes
    content_type: str = ""


def _slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "folge"


def _unique_id(title: str) -> str:
    base = f"folge-{_slug(title)[:34]}"
    candidate = base
    n = 2
    while (PRODUCTIONS / candidate).exists():
        candidate = f"{base}-{n}"
        n += 1
    return candidate


def _parse_multipart(handler: BaseHTTPRequestHandler) -> tuple[dict[str, str], dict[str, list[Upload]]]:
    ctype = handler.headers.get("Content-Type", "")
    if "multipart/form-data" not in ctype:
        raise ProjectError("Multipart form data expected.")
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0 or length > MAX_UPLOAD:
        raise ProjectError("Upload is empty or too large.")
    body = handler.rfile.read(length)
    raw = b"Content-Type: " + ctype.encode() + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    message = BytesParser(policy=policy.default).parsebytes(raw)
    fields: dict[str, str] = {}
    files: dict[str, list[Upload]] = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename:
            files.setdefault(name, []).append(Upload(filename, payload, part.get_content_type()))
        else:
            fields[name] = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
    return fields, files


def _image_upload(upload: Upload, target: Path, alpha: bool = True) -> Path:
    try:
        image = Image.open(io.BytesIO(upload.data))
        image.load()
    except Exception as exc:
        raise ProjectError(f"Bild kann nicht gelesen werden: {upload.filename}") from exc
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGBA" if alpha else "RGB")
    if image.width > 4096 or image.height > 4096:
        image.thumbnail((4096, 4096), Image.Resampling.LANCZOS)
    target.parent.mkdir(parents=True, exist_ok=True)
    target = target.with_suffix(".png")
    image.save(target)
    return target


def _audio_upload(upload: Upload, target: Path) -> Path:
    suffix = Path(upload.filename).suffix.lower()
    if suffix not in {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac"}:
        raise ProjectError("Audioformat nicht unterstützt. Bitte WAV, M4A oder MP3 verwenden.")
    target = target.with_suffix(suffix)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(upload.data)
    return target


def _name_from_file(upload: Upload, prefix: str) -> str:
    stem = Path(upload.filename).stem
    stem = re.sub(r"^(pose|head|expression|mimik)[-_]", "", stem, flags=re.I)
    stem = _slug(stem)
    return stem[:32] or prefix


def _default_shots(duration: float) -> list[Shot]:
    d = duration
    return [
        Shot(0.0, d * 0.27, "wide", 1.00, 1.08, (0.50, 0.55), 0.0, 0.0, 0.18),
        Shot(d * 0.27, d * 0.55, "medium", 1.20, 1.30, (0.50, 0.48), -1.5, 4.0, 0.26),
        Shot(d * 0.55, d * 0.78, "close", 1.62, 1.76, (0.50, 0.30), 3.0, 8.0, 0.35),
        Shot(d * 0.78, d, "wide", 1.22, 1.04, (0.50, 0.55), -2.0, -3.0, 0.18),
    ]


def _parse_direction(text: str, duration: float) -> tuple[list[Shot], list[Gesture], list]:
    shots: list[Shot] = []
    gestures: list[Gesture] = []
    expressions: list[Expression] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        key = parts[0].upper()
        if key == "SHOT" and len(parts) >= 3 and "-" in parts[1]:
            a, b = parts[1].split("-", 1)
            try:
                start, end = float(a), float(b)
            except ValueError:
                continue
            camera = parts[2].lower()
            z0, z1, center, angle, perspective = CAMERA_PRESETS.get(camera, CAMERA_PRESETS["wide"])
            shots.append(Shot(start, end, camera, z0, z1, center, angle, perspective, 0.2))
        elif key == "GESTURE" and len(parts) >= 3:
            try:
                gestures.append(Gesture(float(parts[1]), parts[2].lower(), 0.4))
            except ValueError:
                continue
        elif key in {"EXPRESSION", "MIMIK"} and len(parts) >= 3:
            try:
                expressions.append(Expression(float(parts[1]), parts[2].lower(), 0.35))
            except ValueError:
                continue
    if not shots:
        shots = _default_shots(duration)
    shots = [s for s in shots if 0 <= s.start < s.end <= duration + 0.01]
    return shots, gestures, expressions


def _parse_visemes(text: str, duration: float) -> list[MouthCue]:
    cues: list[MouthCue] = []
    for raw in text.splitlines():
        parts = raw.strip().split()
        if len(parts) >= 3 and parts[0].upper() in {"VISEME", "MUND"}:
            try:
                time = float(parts[1])
                name = parts[2].lower()
            except ValueError:
                continue
            if 0 <= time <= duration:
                cues.append(MouthCue(time, name))
    return cues


def _couch_status() -> dict | None:
    if not COUCH_VIDEO.is_file():
        return None
    return {
        "id": COUCH_ID,
        "title": "Ralle – Couch, Fernbedienung, Fernsehreaktion",
        "duration": 15.0,
        "video": f"/media/{COUCH_ID}/final.mp4",
        "branded": f"/media/{COUCH_ID}/final-branded.mp4" if COUCH_BRANDED.is_file() else None,
        "thumbnail": f"/media/{COUCH_ID}/thumbnail.jpg" if COUCH_THUMB.is_file() else None,
        "contact": f"/media/{COUCH_ID}/contact.jpg" if (COUCH_DIR / "contact.jpg").is_file() else None,
        "tiktok": f"/media/{COUCH_ID}/final-tiktok.mp4" if (COUCH_DIR / "final-tiktok.mp4").is_file() else None,
        "youtube": f"/media/{COUCH_ID}/final-youtube.mp4" if (COUCH_DIR / "final-youtube.mp4").is_file() else None,
        "previews": [f"/media/{COUCH_ID}/{name}" for name in
                     ("preview-remote.jpg", "preview-face.jpg", "preview-couch.jpg")
                     if (COUCH_DIR / name).is_file()],
    }


def _copy_couch_cache() -> bool:
    if not couch_export.MAIN.is_file():
        return False
    COUCH_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(couch_export.MAIN, COUCH_VIDEO)
    if couch_export.BRANDED.is_file():
        shutil.copy2(couch_export.BRANDED, COUCH_BRANDED)
    for source, target in (
        (ROOT / "output" / "ralle-couch-episode-01-thumbnail.jpg", COUCH_THUMB),
        (ROOT / "output" / "ralle-couch-episode-01-contact.jpg", COUCH_DIR / "contact.jpg"),
        (ROOT / "output" / "wildwechsel-ralle-couch-episode-01-tiktok.mp4", COUCH_DIR / "final-tiktok.mp4"),
        (ROOT / "output" / "wildwechsel-ralle-couch-episode-01-youtube.mp4", COUCH_DIR / "final-youtube.mp4"),
        (ROOT / "output" / "couch-preview-04.30.jpg", COUCH_DIR / "preview-remote.jpg"),
        (ROOT / "output" / "couch-preview-08.00.jpg", COUCH_DIR / "preview-face.jpg"),
        (ROOT / "output" / "couch-preview-14.20.jpg", COUCH_DIR / "preview-couch.jpg"),
    ):
        if source.is_file():
            shutil.copy2(source, target)
    return True


def _start_couch_job(force: bool = False) -> str:
    global ACTIVE_JOB
    with ACTIVE_LOCK:
        if ACTIVE_JOB:
            raise ProjectError("Es läuft bereits eine Produktion. Bitte kurz warten.")
        job_id = uuid.uuid4().hex[:12]
        ACTIVE_JOB = job_id
        cached = (not force) and _copy_couch_cache()
        result = {
            "id": COUCH_ID,
            "video": f"/media/{COUCH_ID}/final.mp4",
            "branded": f"/media/{COUCH_ID}/final-branded.mp4" if COUCH_BRANDED.is_file() else None,
            "duration": 15.0,
            "size": [1080, 1920],
        }
        JOBS[job_id] = {
            "id": job_id, "project": COUCH_ID, "status": "done" if cached else "queued",
            "progress": 1.0 if cached else 0.0,
            "message": "Vorhandene Couch-Szene" if cached else "In der Warteschlange",
            "started": time.time(), "result": result if cached else None,
            "finished": time.time() if cached else None,
        }
        if cached:
            ACTIVE_JOB = None
            return job_id

    def worker() -> None:
        global ACTIVE_JOB
        job = JOBS[job_id]
        try:
            COUCH_DIR.mkdir(parents=True, exist_ok=True)
            job.update(status="running", message="Couch-Szene wird gerendert")
            def progress(pct: float, msg: str) -> None:
                with JOBS_LOCK:
                    job.update(progress=min(0.96, pct), message=msg, status="running")
            output = couch_scene.render_video(output=COUCH_VIDEO, progress=progress)
            job.update(progress=0.97, message="Intro und Abspann werden angehängt")
            branded = couch_export.assemble_branded(output, COUCH_BRANDED)
            couch_scene.render_frame(0.6).save(COUCH_THUMB, quality=92)
            result = {
                "id": COUCH_ID,
                "video": f"/media/{COUCH_ID}/final.mp4",
                "branded": f"/media/{COUCH_ID}/final-branded.mp4" if branded.is_file() else None,
                "duration": 15.0,
                "size": [1080, 1920],
            }
            with JOBS_LOCK:
                job.update(status="done", progress=1.0, message="Couch-Szene fertig", result=result,
                           finished=time.time())
        except Exception as exc:
            with JOBS_LOCK:
                job.update(status="error", message=str(exc), error=traceback.format_exc()[-3000:],
                           finished=time.time())
        finally:
            with ACTIVE_LOCK:
                ACTIVE_JOB = None

    threading.Thread(target=worker, daemon=True).start()
    return job_id


def _tv_status() -> dict | None:
    if not TV_VIDEO.is_file():
        return None
    return {
        "id": TV_ID,
        "title": "Ralle – Durch die Mattscheibe",
        "duration": 24.0,
        "video": f"/media/{TV_ID}/final.mp4",
        "thumbnail": f"/media/{TV_ID}/thumbnail.jpg" if TV_THUMB.is_file() else None,
        "contact": f"/media/{TV_ID}/contact.jpg" if TV_CONTACT.is_file() else None,
        "captions": f"/media/{TV_ID}/captions.srt" if TV_SRT.is_file() else None,
        "tiktok": f"/media/{TV_ID}/final-tiktok.mp4" if TV_TIKTOK.is_file() else None,
        "youtube": f"/media/{TV_ID}/final-youtube.mp4" if TV_YOUTUBE.is_file() else None,
    }


def _copy_tv_cache() -> bool:
    source = tv_portal.YOUTUBE if tv_portal.YOUTUBE.is_file() else tv_portal.OUTPUT
    if not source.is_file():
        return False
    TV_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, TV_VIDEO)
    if tv_portal.TIKTOK.is_file():
        shutil.copy2(tv_portal.TIKTOK, TV_TIKTOK)
    if tv_portal.YOUTUBE.is_file():
        shutil.copy2(tv_portal.YOUTUBE, TV_YOUTUBE)
    tv_portal.frame_at(10.5).save(TV_THUMB, quality=92)
    contact = tv_portal.make_contact_sheet()
    if contact.is_file():
        shutil.copy2(contact, TV_CONTACT)
    srt = tv_portal.PROJECT / "voice" / "captions.srt"
    if srt.is_file():
        shutil.copy2(srt, TV_SRT)
    meta = {
        "id": TV_ID,
        "title": "Ralle – Durch die Mattscheibe",
        "duration": 24.0,
        "size": [1080, 1920],
        "fps": 24,
        "format": "9:16",
        "notes": "Lokale CPU-Produktion; realistische Platte 07 nur als Übergang, Cartoon-Welt aus freigegebener Couch-Zeichnung 06.",
    }
    (TV_DIR / "project.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def _start_tv_portal_job(force: bool = False) -> str:
    global ACTIVE_JOB
    with ACTIVE_LOCK:
        if ACTIVE_JOB:
            raise ProjectError("Es läuft bereits eine Produktion. Bitte kurz warten.")
        job_id = uuid.uuid4().hex[:12]
        ACTIVE_JOB = job_id
        cached = (not force) and _copy_tv_cache()
        result = {
            "id": TV_ID,
            "video": f"/media/{TV_ID}/final.mp4",
            "duration": 24.0,
            "size": [1080, 1920],
        }
        JOBS[job_id] = {
            "id": job_id, "project": TV_ID, "status": "done" if cached else "queued",
            "progress": 1.0 if cached else 0.0,
            "message": "Vorhandene TV-Portal-Szene" if cached else "In der Warteschlange",
            "started": time.time(), "result": result if cached else None,
            "finished": time.time() if cached else None,
        }
        if cached:
            ACTIVE_JOB = None
            return job_id

    def worker() -> None:
        global ACTIVE_JOB
        job = JOBS[job_id]
        try:
            job.update(status="running", message="TV-Portal wird gerendert")
            def progress(pct: float, msg: str) -> None:
                with JOBS_LOCK:
                    job.update(progress=min(0.98, pct), message=msg, status="running")
            tv_portal.render_video(force=True, progress=progress)
            job.update(progress=0.96, message="TikTok- und YouTube-Fassung")
            tv_portal.export_profiles(progress=progress)
            _copy_tv_cache()
            result = {
                "id": TV_ID,
                "video": f"/media/{TV_ID}/final.mp4",
                "duration": 24.0,
                "size": [1080, 1920],
            }
            with JOBS_LOCK:
                job.update(status="done", progress=1.0, message="TV-Portal fertig", result=result,
                           finished=time.time())
        except Exception as exc:
            with JOBS_LOCK:
                job.update(status="error", message=str(exc), error=traceback.format_exc()[-3000:],
                           finished=time.time())
        finally:
            with ACTIVE_LOCK:
                ACTIVE_JOB = None

    threading.Thread(target=worker, daemon=True).start()
    return job_id


def _start_rig_episode_job(script_text: str, title: str) -> str:
    global ACTIVE_JOB
    script = rig_episode.parse_script(script_text)
    if title.strip():
        script.title = title.strip()[:80]
    with ACTIVE_LOCK:
        if ACTIVE_JOB:
            raise ProjectError("Es läuft bereits eine Produktion. Bitte kurz warten.")
        job_id = uuid.uuid4().hex[:12]
        ACTIVE_JOB = job_id
        project_id = _unique_id(script.title or "rig-folge")
        JOBS[job_id] = {"id": job_id, "project": project_id, "status": "queued",
                        "progress": 0.0, "message": "Drehbuch wird vorbereitet",
                        "started": time.time()}

    def worker() -> None:
        global ACTIVE_JOB
        job = JOBS[job_id]
        try:
            def progress(pct: float, msg: str) -> None:
                with JOBS_LOCK:
                    job.update(progress=min(.99, pct), message=msg, status="running")
            job.update(status="running", message="Rig-Folge wird gerendert")
            result = rig_episode.render_script(script, project_id, force=True, progress=progress)
            with JOBS_LOCK:
                job.update(status="done", progress=1.0, message="Rig-Folge fertig",
                           result=result, finished=time.time())
        except Exception as exc:
            with JOBS_LOCK:
                job.update(status="error", message=str(exc),
                           error=traceback.format_exc()[-3000:], finished=time.time())
        finally:
            with ACTIVE_LOCK:
                ACTIVE_JOB = None

    threading.Thread(target=worker, daemon=True).start()
    return job_id


def _project_list() -> list[dict]:
    ensure_dirs()
    result = []
    for directory in sorted(PRODUCTIONS.iterdir(), reverse=True):
        path = directory / "project.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            video = directory / "final.mp4"
            branded = directory / "final-branded.mp4"
            thumb = directory / "thumbnail.jpg"
            captions = directory / "captions.srt"
            result.append({
                "id": data.get("id", directory.name),
                "title": data.get("title", directory.name),
                "duration": data.get("duration"),
                "size": data.get("size"),
                "video": f"/media/{directory.name}/final.mp4" if video.is_file() else None,
                "branded": f"/media/{directory.name}/final-branded.mp4" if branded.is_file() else None,
                "thumbnail": f"/media/{directory.name}/thumbnail.jpg" if thumb.is_file() else None,
                "captions": f"/media/{directory.name}/captions.srt" if captions.is_file() else None,
                "tiktok": f"/media/{directory.name}/final-tiktok.mp4" if (directory / "final-tiktok.mp4").is_file() else None,
                "youtube": f"/media/{directory.name}/final-youtube.mp4" if (directory / "final-youtube.mp4").is_file() else None,
            })
        except Exception:
            continue
    return result


def _start_job(project_id: str) -> str:
    global ACTIVE_JOB
    with ACTIVE_LOCK:
        if ACTIVE_JOB:
            raise ProjectError("Es läuft bereits eine Produktion. Bitte kurz warten.")
        job_id = uuid.uuid4().hex[:12]
        ACTIVE_JOB = job_id
        JOBS[job_id] = {"id": job_id, "project": project_id, "status": "queued",
                        "progress": 0.0, "message": "In der Warteschlange", "started": time.time()}
    def worker() -> None:
        global ACTIVE_JOB
        job = JOBS[job_id]
        try:
            job.update(status="running", message="Projekt wird geladen")
            project = load_project(PRODUCTIONS / project_id)
            def progress(pct: float, msg: str) -> None:
                with JOBS_LOCK:
                    job.update(progress=min(0.99, pct), message=msg, status="running")
            result = produce(project, progress=progress)
            with JOBS_LOCK:
                job.update(status="done", progress=1.0, message="MP4 fertig", result=result, finished=time.time())
        except Exception as exc:
            with JOBS_LOCK:
                job.update(status="error", message=str(exc), error=traceback.format_exc()[-3000:], finished=time.time())
        finally:
            with ACTIVE_LOCK:
                ACTIVE_JOB = None
    threading.Thread(target=worker, daemon=True).start()
    return job_id


def create_project(fields: dict[str, str], files: dict[str, list[Upload]], produce_now: bool) -> dict:
    ensure_dirs()
    title = (fields.get("title") or "Neue Folge").strip()[:80]
    duration = float(fields.get("duration") or 15)
    duration = max(4.0, min(60.0, duration))
    aspect = fields.get("format") or "9:16"
    size = ASPECTS.get(aspect, ASPECTS["9:16"])
    project_id = _unique_id(title)
    base = PRODUCTIONS / project_id
    layers = base / "layers"
    audio = base / "audio"
    layers.mkdir(parents=True, exist_ok=True)
    audio.mkdir(parents=True, exist_ok=True)

    if not files.get("background"):
        raise ProjectError("Hintergrundbild fehlt.")
    if not files.get("reference"):
        raise ProjectError("Charakterzeichnung fehlt.")
    background = _image_upload(files["background"][0], layers / "background", alpha=False)
    reference = _image_upload(files["reference"][0], layers / "reference", alpha=True)

    rig_dir = layers / "rig"
    layer_dir: Path | None = None
    if files.get("rig"):
        rig_dir.mkdir(parents=True, exist_ok=True)
        for upload in files["rig"]:
            if Path(upload.filename).suffix.lower() not in {".png", ".webp"}:
                raise ProjectError("Rig-Ebenen müssen transparente PNG- oder WebP-Dateien sein.")
            stem = _slug(Path(upload.filename).stem)
            _image_upload(upload, rig_dir / stem, alpha=True)
        meta_upload = (files.get("rigmeta") or [None])[0]
        if meta_upload is not None:
            try:
                meta = json.loads(meta_upload.data.decode("utf-8"))
            except Exception as exc:
                raise ProjectError("rig.json ist keine gültige JSON-Datei.") from exc
            (rig_dir / "rig.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        if not (rig_dir / "base.png").is_file() and not (rig_dir / "body.png").is_file():
            # The approved reference is the safe fallback, never a new figure.
            Image.open(reference).convert("RGBA").save(rig_dir / "base.png")
        layer_dir = rig_dir

    pose_dir = rig_dir if layer_dir else layers
    poses: dict[str, Path] = {}
    for upload in files.get("poses", []):
        name = _name_from_file(upload, "pose")
        poses[name] = _image_upload(upload, pose_dir / f"pose-{name}", alpha=True)
    expressions: dict[str, Path] = {}
    for upload in files.get("expressions", []):
        name = _name_from_file(upload, "head")
        expressions[name] = _image_upload(upload, pose_dir / f"head-{name}", alpha=True)
    if "idle" not in poses:
        poses["idle"] = reference

    voice = None
    music = None
    if files.get("voice"):
        voice = _audio_upload(files["voice"][0], audio / "voice")
    if files.get("music"):
        music = _audio_upload(files["music"][0], audio / "music")
    if fields.get("testsound") == "1" and not voice and not music:
        voice = audio / "voice-testsignal.wav"
        music = audio / "music-test.wav"
        make_test_audio(voice, music, duration=duration)

    direction = fields.get("direction", "")[:4000]
    shots, gestures, expression_cues = _parse_direction(direction, duration)
    mouth_cues = _parse_visemes(direction, duration)
    # Never invent a pose. In layer mode the rig itself decides whether a
    # named pose exists and falls back to its approved idle drawing.
    if layer_dir is None:
        gestures = [g if g.pose in poses else Gesture(g.time, "idle", g.blend) for g in gestures]
        expression_cues = [e for e in expression_cues if e.name in expressions]
    if not gestures:
        gestures = [Gesture(0.0, "idle", 0.0)]
    elif gestures[0].time > 0:
        gestures.insert(0, Gesture(0.0, "idle", 0.0))
    if expressions and not expression_cues:
        expression_cues = [Expression(0.0, "neutral" if "neutral" in expressions else next(iter(expressions)), 0.0)]

    episode = fields.get("episode", "").strip()
    notes = f"Folge {episode}. " if episode else ""
    notes += "Nur lokal produziert. Rechte an Bildern, Stimme und Musik prüfen."
    project = Project(
        id=project_id,
        title=title,
        base=base,
        size=size,
        fps=24,
        duration=duration,
        background=background,
        character_reference=reference,
        poses=poses,
        expressions=expressions,
        shots=shots,
        gestures=gestures,
        expression_cues=expression_cues,
        mouth_cues=mouth_cues,
        layer_dir=layer_dir,
        layer_meta={"source": "imported-layers"} if layer_dir else {},
        voice=voice,
        music=music,
        voice_gain=1.0,
        music_gain=0.28,
        direction=direction,
        notes=notes,
    )
    project.validate()
    project.save()
    result = {"id": project_id, "project": project.to_dict()}
    if produce_now:
        result["job"] = _start_job(project_id)
    return result


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "RalleStudio/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[studio] {self.address_string()} {fmt % args}", flush=True)

    def _json(self, data, status: int = 200) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _error(self, message: str, status: int = 400) -> None:
        self._json({"error": message}, status)

    def _body_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0 or length > 64 * 1024:
            raise ProjectError("JSON-Daten fehlen oder sind zu groß.")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _serve_file(self, path: Path, download: bool = False) -> None:
        if not path.is_file():
            self._error("Datei nicht gefunden.", 404)
            return
        stat = path.stat()
        ctype, _ = mimetypes.guess_type(path.name)
        ctype = ctype or "application/octet-stream"
        start, end = 0, stat.st_size - 1
        range_header = self.headers.get("Range")
        status = 200
        if range_header and range_header.startswith("bytes="):
            try:
                raw = range_header.split("=", 1)[1].split(",", 1)[0]
                a, b = raw.split("-", 1)
                start = int(a) if a else 0
                end = int(b) if b else end
                start = max(0, start)
                end = min(end, stat.st_size - 1)
                if start > end:
                    raise ValueError
                status = 206
            except ValueError:
                start, end = 0, stat.st_size - 1
                status = 200
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{stat.st_size}")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
        self.end_headers()
        with path.open("rb") as handle:
            handle.seek(start)
            remaining = length
            while remaining > 0:
                chunk = handle.read(min(1024 * 128, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path in {"/", "/index.html"}:
                html = Path(__file__).with_name("webui.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(html)
                return
            if path == "/api/status":
                self._json({"ok": True, "ffmpeg": environment_status().get("ffmpeg"),
                            "projects": _project_list(), "couch": _couch_status(), "tv_portal": _tv_status()})
                return
            if path.startswith("/api/projects/"):
                project_id = path.split("/")[3]
                project = load_project(PRODUCTIONS / project_id)
                self._json(project.to_dict())
                return
            if path.startswith("/api/jobs/"):
                job_id = path.split("/")[3]
                with JOBS_LOCK:
                    job = dict(JOBS.get(job_id, {}))
                if not job:
                    self._error("Job nicht gefunden.", 404)
                else:
                    self._json(job)
                return
            if path.startswith("/media/"):
                parts = path.split("/", 3)
                if len(parts) < 4:
                    self._error("Pfad ungültig.", 400); return
                root = PRODUCTIONS.resolve()
                target = (root / parts[2] / parts[3]).resolve()
                if not target.is_relative_to(root):
                    self._error("Zugriff verweigert.", 403); return
                self._serve_file(target)
                return
            if path.startswith("/download/"):
                parts = path.split("/", 3)
                if len(parts) < 4:
                    self._error("Pfad ungültig.", 400); return
                root = PRODUCTIONS.resolve()
                target = (root / parts[2] / parts[3]).resolve()
                if not target.is_relative_to(root):
                    self._error("Zugriff verweigert.", 403); return
                self._serve_file(target, download=True)
                return
            self._error("Nicht gefunden.", 404)
        except Exception as exc:
            self._error(str(exc), 500)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)
        try:
            if path == "/api/rig-episode":
                payload = self._body_json()
                script_text = str(payload.get("script") or "").strip()
                title = str(payload.get("title") or "").strip()
                if not script_text:
                    raise ProjectError("Drehbuch fehlt.")
                job = _start_rig_episode_job(script_text, title)
                self._json({"job": job}, 201)
                return
            if path == "/api/projects":
                fields, files = _parse_multipart(self)
                result = create_project(fields, files, produce_now=fields.get("produce") == "1")
                self._json(result, 201)
                return
            if path == "/api/test-layer":
                duration = float(query.get("duration", ["6"])[0])
                duration = max(4.0, min(20.0, duration))
                project = default_layer_project("layer-import-test", duration=duration)
                job = _start_job(project.id)
                self._json({"id": project.id, "job": job}, 201)
                return
            if path == "/api/test-lipsync":
                voice = ROOT / "productions" / "voice-samples" / "sample-1-warm.mp3"
                timeline = ROOT / "productions" / "voice-samples" / "timeline" / "lipsync.json"
                project = default_lipsync_project("ralle-lipsync-test", voice_path=voice,
                                                  timeline_path=timeline, duration=15.0)
                job = _start_job(project.id)
                self._json({"id": project.id, "job": job}, 201)
                return
            if path == "/api/tv-portal":
                force = query.get("force", ["0"])[0] == "1"
                job = _start_tv_portal_job(force=force)
                self._json({"id": TV_ID, "job": job}, 201)
                return
            if path == "/api/test-couch":
                force = query.get("force", ["0"])[0] == "1"
                job = _start_couch_job(force=force)
                self._json({"id": COUCH_ID, "job": job}, 201)
                return
            if path == "/api/test":
                duration = float(query.get("duration", ["15"])[0])
                duration = max(4.0, min(60.0, duration))
                project = default_test_project("technik-test-15s", duration=duration)
                job = _start_job(project.id)
                self._json({"id": project.id, "job": job}, 201)
                return
            match = re.fullmatch(r"/api/projects/([^/]+)/produce", path)
            if match:
                project_id = match.group(1)
                load_project(PRODUCTIONS / project_id)
                job = _start_job(project_id)
                self._json({"job": job}, 202)
                return
            match = re.fullmatch(r"/api/projects/([^/]+)/preview", path)
            if match:
                project_id = match.group(1)
                project = load_project(PRODUCTIONS / project_id)
                t = float(query.get("t", ["2"])[0])
                t = max(0.0, min(project.duration - 0.02, t))
                output = project.base / "preview.jpg"
                render_preview(project, t, output)
                self._json({"image": f"/media/{project_id}/preview.jpg", "t": t})
                return
            self._error("Nicht gefunden.", 404)
        except RalleStudioError as exc:
            self._error(str(exc), 400)
        except Exception as exc:
            traceback.print_exc()
            self._error(str(exc), 500)


def run(host: str = "0.0.0.0", port: int = 12000) -> None:
    ensure_dirs()
    server = ThreadingHTTPServer((host, port), StudioHandler)
    print(f"Wildwechsel FM Studio: http://{host}:{port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=12000)
    args = parser.parse_args()
    run(args.host, args.port)
