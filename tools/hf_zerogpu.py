#!/usr/bin/env python3
"""Reproducible adapter for the free Hugging Face ZeroGPU Spaces.

This is intentionally a thin adapter: it calls the public Space API and records
the exact inputs. It does not bypass quotas, log in, or use paid services.

Examples:
  python tools/hf_zerogpu.py --space ltx-first-last --dry-run
  python tools/hf_zerogpu.py --space wan-i2v \
      --first productions/hf-ltx-test/input/orig_0.0.png \
      --prompt "..." --duration 3.5 --output output/hf-wan.mp4
"""
import argparse
import json
import shutil
import sys
import tempfile
import wave
from datetime import datetime, timezone
from pathlib import Path

from gradio_client import Client, handle_file

SPACES = {
    "ltx-first-last": {
        "repo": "linoyts/LTX-2-3-First-Last-Frame",
        "api": "/generate_video",
        "kind": "ltx",
    },
    "wan-i2v": {
        "repo": "zerogpu-aoti/wan2-2-fp8da-aoti-faster",
        "api": "/generate_video",
        "kind": "wan",
    },
}

WAN_NEGATIVE = (
    "色调艳丽, 过曝, 静态, 细节模糊不清, 字幕, 风格, 作品, 画作, 画面, 静止, 整体发灰, "
    "最差质量, 低质量, JPEG压缩残留, 丑陋的, 残缺的, 多余的手指, 画得不好的手部, "
    "画得不好的脸部, 畸形的, 毁容的, 形态畸形的肢体, 手指融合, 静止不动的画面, "
    "杂乱的背景, 三条腿, 背景人很多, 倒着走"
)


def make_silence(path: Path, seconds: float) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\x00\x00" * int(24000 * seconds))
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--space", choices=sorted(SPACES), required=True)
    ap.add_argument("--first", required=True)
    ap.add_argument("--last")
    ap.add_argument("--audio")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--negative", default="")
    ap.add_argument("--duration", type=float, default=3.5)
    ap.add_argument("--width", type=int, default=768)
    ap.add_argument("--height", type=int, default=512)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=6)
    ap.add_argument("--output", required=True)
    ap.add_argument("--manifest", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    spec = SPACES[args.space]
    client = Client(spec["repo"], verbose=False)
    api = client.view_api(return_format="dict")
    endpoint = api["named_endpoints"].get(spec["api"])
    if endpoint is None:
        print(f"Endpoint {spec['api']} not found on {spec['repo']}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(json.dumps({"space": spec["repo"], "api": spec["api"], "parameters": endpoint["parameters"]}, indent=2))
        return 0

    first = Path(args.first)
    if not first.is_file():
        print(f"Missing first frame: {first}", file=sys.stderr)
        return 2

    tmpdir = Path(tempfile.mkdtemp(prefix="hf-zerogpu-"))
    audio = Path(args.audio) if args.audio else make_silence(tmpdir / "silence.wav", max(5.0, args.duration))
    if not audio.is_file():
        print(f"Missing audio: {audio}", file=sys.stderr)
        return 2

    record = {
        "created": datetime.now(timezone.utc).isoformat(),
        "space": spec["repo"],
        "api": spec["api"],
        "inputs": {
            "first": str(first),
            "last": str(args.last) if args.last else None,
            "audio": str(audio),
            "prompt": args.prompt,
            "negative": args.negative,
            "duration": args.duration,
            "width": args.width,
            "height": args.height,
            "seed": args.seed,
            "steps": args.steps,
        },
    }

    try:
        if spec["kind"] == "ltx":
            if not args.last:
                print("LTX first-last needs --last", file=sys.stderr)
                return 2
            result = client.predict(
                handle_file(str(first)),
                handle_file(args.last),
                handle_file(str(audio)),
                args.prompt,
                args.duration,
                False,
                args.seed,
                False,
                args.height,
                args.width,
                api_name=spec["api"],
            )
        else:
            result = client.predict(
                handle_file(str(first)),
                args.prompt,
                args.steps,
                args.negative or WAN_NEGATIVE,
                args.duration,
                1.0,
                1.0,
                args.seed,
                False,
                api_name=spec["api"],
            )
    except Exception as exc:  # quota/auth/queue errors must stay visible
        record["error"] = f"{type(exc).__name__}: {exc}"
        print(record["error"], file=sys.stderr)
        manifest = Path(args.manifest) if args.manifest else Path(args.output).with_suffix(".json")
        manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 3

    record["raw_result"] = repr(result)
    video = result[0] if isinstance(result, (tuple, list)) and result else None
    if not video:
        record["error"] = "Space returned no video (check quota and Space logs)"
        print(record["error"], file=sys.stderr)
        manifest = Path(args.manifest) if args.manifest else Path(args.output).with_suffix(".json")
        manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 4

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(video, output)
    record["output"] = str(output)
    record["bytes"] = output.stat().st_size
    manifest = Path(args.manifest) if args.manifest else output.with_suffix(".json")
    manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "bytes": record["bytes"], "manifest": str(manifest)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
