from __future__ import annotations

import json
import unittest
from pathlib import Path

from ralle_anim.tv_portal import DURATION, OUT_SIZE, PROJECT, frame_at


class TvPortalTest(unittest.TestCase):
    def test_key_frames_have_the_vertical_master_size(self) -> None:
        for t in (0.8, 2.5, 3.2, 4.8, 5.5, 10.5, 14.2, 18.0, 22.8):
            with self.subTest(t=t):
                frame = frame_at(t)
                self.assertEqual(frame.size, OUT_SIZE)
                self.assertEqual(frame.mode, "RGB")
                # A flat fill would mean a broken layer or a missing cutout.
                self.assertGreater(len(frame.getcolors(maxcolors=OUT_SIZE[0] * OUT_SIZE[1]) or []), 50)

    def test_timeline_is_twenty_four_seconds_and_voice_is_inside_it(self) -> None:
        path = PROJECT / "voice" / "lipsync.json"
        if not path.is_file():
            self.skipTest("voice timeline not generated in this checkout")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["duration"], DURATION)
        self.assertGreaterEqual(len(data["lines"]), 4)
        for line in data["lines"]:
            self.assertGreater(line["end"], line["start"])
            self.assertLessEqual(line["end"], DURATION)

    def test_audio_mix_has_the_master_duration(self) -> None:
        import wave

        path = PROJECT / "mix.wav"
        if not path.is_file():
            self.skipTest("audio mix not generated in this checkout")
        with wave.open(str(path), "rb") as w:
            self.assertEqual(w.getframerate(), 48000)
            self.assertEqual(w.getnchannels(), 2)
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), DURATION, places=2)


if __name__ == "__main__":
    unittest.main()
