from __future__ import annotations

import json
import unittest

from ralle_anim.film_short import DURATION, OUT_SIZE, PROJECT, frame_at, wave_pose


class FilmShortTest(unittest.TestCase):
    def test_key_frames_have_the_vertical_master_size(self) -> None:
        for t in (0.6, 5.9, 7.8, 8.6, 10.8, 14.8, 16.2, 18.6, 20.0, 23.0):
            with self.subTest(t=t):
                frame = frame_at(t)
                self.assertEqual(frame.size, OUT_SIZE)
                self.assertEqual(frame.mode, "RGB")
                self.assertGreater(len(frame.getcolors(maxcolors=OUT_SIZE[0] * OUT_SIZE[1]) or []), 100)

    def test_wave_pose_is_a_clean_cutout(self) -> None:
        pose = wave_pose()
        self.assertEqual(pose.mode, "RGBA")
        alpha = pose.getchannel("A")
        self.assertGreater(alpha.getbbox()[2] - alpha.getbbox()[0], 100)
        self.assertEqual(alpha.getextrema()[0], 0)

    def test_voice_line_fits_the_edit(self) -> None:
        path = PROJECT / "voice" / "lipsync.json"
        if not path.is_file():
            self.skipTest("voice timeline not generated in this checkout")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["duration"], DURATION)
        self.assertTrue(data["lines"])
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
