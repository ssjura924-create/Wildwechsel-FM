# Wan 2.2 – Wildwechsel FM

Isolated experimental integration. Existing main branch remains untouched.
This uses the public ZeroGPU Space, not a paid inference endpoint:
https://huggingface.co/spaces/multimodalart/wan-2-2-first-last-frame

## First test
Use two PNG frames taken from the approved original clips (do not put them or tokens in this public repository).
- Start: Ralle flying inside the television tunnel, before the next entry into the TV.
- End: first frame of the approved hand-drawn Canva clip, Ralle emerging from the TV.
- Both frames should have the same aspect ratio; no added effects.
- Existing footage has a visible outfit mismatch, including goggles versus a cap. The test should transition naturally toward the approved ending; subsequent scenes should lock the final outfit.

On a machine with Python and outbound internet:
```sh
python -m pip install gradio_client
python wan22/generate_transition.py --inspect
python wan22/generate_transition.py START.png END.png --allow-upload --seconds 3.1 --output transition.mp4
```

Optional: set HF_TOKEN as a private environment variable, never commit it.
The two images are sent to a public third-party Space for processing when --allow-upload is present.
Shared GPU quotas may prevent generation; no automatic retry or paid fallback.
The endpoint signature is based on the published app.py; live API and generation still need to be tested.

On iPhone: use the Space directly, upload Start Frame and End Frame, paste the prompt from the Python script, choose 3.1 seconds and 8 steps, then Generate Video.

## Acceptance
Compare the first and last output frames against the source footage. Reject character replacements, extra limbs, hard cuts, artificial overlay effects and unwanted costumes. Keep original clips untouched. Review before adding audio or publishing.

## Hand / OpenHands
Run --inspect first; only use the free Space when the supplied files are authorized for upload. If the machine has a supported GPU, inspect the official ComfyUI first/last-frame workflow instead:
https://docs.comfy.org/tutorials/video/wan/wan2_2
Do not rent GPUs or pay for APIs. Report actual generated output, error logs, GPU availability and model versions. No publication.
