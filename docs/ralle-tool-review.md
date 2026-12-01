# Ralle Studio — preliminary tool review (2026-12-01)

This is a documentation-only integration proposal, not a software security certification or completed animation engine. No external code is installed, executed or authorized by this document.

| Candidate | Preliminary finding | Decision |
|---|---|---|
| Rhubarb Lip Sync | MIT, phonetic recognizer for non-English audio; requires fixed mouth assets and a German test. https://github.com/DanielSWolf/rhubarb-lip-sync/blob/master/LICENSE.md | Pilot after isolated release verification |
| Motion Video Production Skill | MIT; staged storyboard/keyframe/clip checks; external scripts, APIs and dependencies not audited. https://github.com/unclejobs-ai/motion-video-skill/blob/main/LICENSE | Use workflow concepts in our own skill; no automatic installation |
| Remotion | Creator free license subject to eligibility (individual or team up to three); separate terms for other deployments. https://www.remotion.dev/docs/license/pricing | Evaluate for private creator rendering; no paid services |
| animeStudio | SVG character rigs and animation; LICENSE path did not resolve; package manifest lists workspace dependencies and pnpm. https://github.com/denerFernandes/animeStudio | Hold until explicit license, maintenance and dependency verification |
| IPAdapter Plus | GPL-3.0; model licenses separate. https://github.com/cubiq/ComfyUI_IPAdapter_plus/blob/main/LICENSE | Hold until model rights and compute availability verified |
| Wan2.2 Animate | Apache-2.0 model card; heavy GPU needs. https://huggingface.co/Wan-AI/Wan2.2-Animate-14B | Defer until budget/compute and character consistency test |
 
## Pilot (not yet run)
1. Use creator-approved, rights-cleared original Ralle reference and a layered SVG or PNG mouth-shape set, kept outside public git until publication approval.
2. Verify a pinned Rhubarb release and checksum/provenance where available; inspect build/runtime dependencies and vulnerabilities; isolate without secrets or network. Generate mouth cues from an existing German Piper WAV (phonetic recognizer).
3. Review mouth timing and identity on an 8-second scene: Ralle sits on his couch, looks at the TV, reacts with a dry German remark, then holds a short quiet beat. No unintended objects or changes.
4. Review Remotion license for intended deployment and pin/scan dependencies before installation. If eligible, test 1080x1920 output locally or on a controlled runner within existing limits. No paid services or publishing.
5. Compare against original approved references, verify audio, identity, duration and aspect ratio, retain reviewed clips. If any gate fails, stop and record the reason.

The existing GitHub Actions preview/episode workflow remains unchanged. This branch adds an original project skill; no claim that external maintainers are collaborating or that a third-party skill is installed in ChatGPT.
