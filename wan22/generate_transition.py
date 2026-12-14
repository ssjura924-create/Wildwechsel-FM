"""Single-attempt Wan 2.2 transition using a public Hugging Face ZeroGPU Space.
No paid API, no retry, no publishing. Requires gradio_client and two local PNGs.
"""
import argparse
import os
import shutil
from pathlib import Path
from gradio_client import Client, handle_file

SPACE = "multimodalart/wan-2-2-first-last-frame"
PROMPT = ("One continuous forward camera flight through a colorful television tube. "
          "The same anthropomorphic raccoon Ralle gradually changes from realistic fur "
          "to classic hand-drawn 2D cel animation, first paws, then face, then entire body. "
          "Keep his original retro tracksuit, markings and proportions. No new accessories. "
          "End exactly at the supplied cartoon frame. Smooth physical motion, no hard cuts.")
NEGATIVE = ("human, cat, different raccoon, clothing change, goggles, extra limbs, "
            "lightning, text, logo, watermark, still image, hard cut, flicker")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("start", nargs="?")
    p.add_argument("end", nargs="?")
    p.add_argument("--inspect", action="store_true", help="Inspect API only, no GPU generation")
    p.add_argument("--output", default="wan22_transition.mp4")
    p.add_argument("--seconds", type=float, default=3.1)
    p.add_argument("--prompt", default=PROMPT)
    p.add_argument("--allow-upload", action="store_true", help="Consent to send both images to public Space")
    a = p.parse_args()
    if not a.inspect:
        if not a.allow_upload or not a.start or not a.end:
            p.error("Two local images and --allow-upload required.")
        if not 0.5 <= a.seconds <= 5.0:
            p.error("Duration must be between 0.5 and 5 seconds.")
        for path in (a.start, a.end):
            if not Path(path).is_file():
                p.error(f"Missing file: {path}")
        if Path(a.output).exists():
            p.error("Output already exists; choose a different name.")
    client = Client(SPACE, hf_token=os.environ.get("HF_TOKEN") or None, verbose=False)
    if a.inspect:
        client.view_api()
        return
    try:
        result = client.predict(
            handle_file(a.start), handle_file(a.end), a.prompt, NEGATIVE,
            a.seconds, 8, 1.0, 1.0, 42, False, api_name="/generate_video"
        )
        video = result[0] if isinstance(result, (tuple, list)) else result
        if isinstance(video, dict):
            video = video.get("video") or video.get("path")
            if isinstance(video, dict):
                video = video.get("path")
        if not video or not Path(video).is_file():
            raise RuntimeError("Unexpected response; inspect API and result format.")
        dest = Path(a.output)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as target, open(video, "rb") as source:
            shutil.copyfileobj(source, target)
        print(f"Saved: {dest}")
    except Exception as exc:
        raise SystemExit(f"Wan failed, no automatic retry or paid fallback: {exc}") from exc

if __name__ == "__main__":
    main()
