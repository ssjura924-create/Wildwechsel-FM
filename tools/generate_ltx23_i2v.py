#!/usr/bin/env python3
"""Generate an image-to-video clip with the free LTX-2.3 ZeroGPU Space.

The Space is free to use within the normal Hugging Face ZeroGPU quota.  No
account, API key or paid endpoint is required for the anonymous quota.  The
caller is responsible for checking the model licence and the generated result.

Example:
    python tools/generate_ltx23_i2v.py \
        --image productions/flow-free-ralle-startle/input/start-7.5.png \
        --prompt-file productions/flow-free-ralle-startle/prompt-startle.txt \
        --duration 2.5 --height 512 --width 896 --seed 31415 \
        --output productions/flow-free-ralle-startle/attempts/ltx23-startle.mp4
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--prompt", default="")
    parser.add_argument("--prompt-file")
    parser.add_argument("--output", required=True)
    parser.add_argument("--manifest")
    parser.add_argument("--space", default="Lightricks/LTX-2-3")
    parser.add_argument("--api", default="/generate_video")
    parser.add_argument("--duration", type=float, default=2.5)
    parser.add_argument("--height", type=int, default=512)
    parser.add_argument("--width", type=int, default=896)
    parser.add_argument("--seed", type=int, default=31415)
    parser.add_argument("--randomize-seed", action="store_true")
    parser.add_argument("--enhance-prompt", action="store_true")
    args = parser.parse_args()

    try:
        from gradio_client import Client, handle_file
    except ModuleNotFoundError:
        print(
            "gradio_client is missing. Create an isolated environment and install it:\n"
            "  python3 -m venv /tmp/wwfm-venv\n"
            "  /tmp/wwfm-venv/bin/pip install gradio_client",
            file=sys.stderr,
        )
        return 2

    image = Path(args.image)
    if not image.is_file():
        print(f"Missing image: {image}", file=sys.stderr)
        return 2

    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    else:
        prompt = args.prompt
    if not prompt.strip():
        print("Empty prompt", file=sys.stderr)
        return 2

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    client = Client(args.space, verbose=False)
    result = client.predict(
        handle_file(str(image)),
        prompt,
        args.duration,
        args.enhance_prompt,
        args.seed,
        args.randomize_seed,
        args.height,
        args.width,
        api_name=args.api,
    )
    video_path = result[0] if isinstance(result, (tuple, list)) else result
    if not video_path:
        print(f"No video returned: {result!r}", file=sys.stderr)
        return 3

    shutil.copyfile(video_path, output)
    record = {
        "created": datetime.now(timezone.utc).isoformat(),
        "space": args.space,
        "api": args.api,
        "image": str(image),
        "prompt": prompt,
        "duration": args.duration,
        "height": args.height,
        "width": args.width,
        "seed": result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else args.seed,
        "randomize_seed": args.randomize_seed,
        "enhance_prompt": args.enhance_prompt,
        "result": result,
        "output": str(output),
    }
    if args.manifest:
        manifest = Path(args.manifest)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
