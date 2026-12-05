import json
import tempfile
import unittest
import wave
from pathlib import Path

from PIL import Image

from ralle_anim import couch_scene, motion, world_transition
from ralle_anim.series import Episode, SeriesLedger
from ralle_anim.config import ROOT


class CouchTimelineTests(unittest.TestCase):
    def test_shots_cover_fifteen_seconds_without_gaps(self):
        shots = couch_scene.SHOTS
        self.assertEqual(shots[0].start, 0.0)
        self.assertEqual(shots[-1].end, 15.0)
        for a, b in zip(shots, shots[1:]):
            self.assertAlmostEqual(a.end, b.start, places=6)

    def test_frames_are_vertical_hd_and_change(self):
        first = couch_scene.render_frame(0.7)
        face = couch_scene.render_frame(8.0)
        self.assertEqual(first.size, (1080, 1920))
        self.assertEqual(face.size, (1080, 1920))
        self.assertNotEqual(first.tobytes(), face.tobytes())

    def test_remote_and_tv_inserts_render(self):
        remote = couch_scene.render_frame(4.2)
        tv = couch_scene.render_frame(5.2)
        for image in (remote, tv):
            self.assertEqual(image.size, (1080, 1920))
            self.assertIsNotNone(image.getbbox())

    def test_audio_is_exactly_fifteen_seconds_stereo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = couch_scene.build_audio(Path(tmp) / "scene.wav")
            with wave.open(str(path), "rb") as w:
                self.assertEqual(w.getnchannels(), 2)
                self.assertEqual(w.getframerate(), 48000)
                self.assertEqual(w.getnframes(), 15 * 48000)


class VoiceAndPrepTests(unittest.TestCase):
    def test_three_voice_variants_are_documented(self):
        path = ROOT / "productions" / "voice-samples-v2" / "samples.json"
        self.assertTrue(path.is_file())
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(data["variants"]), 3)
        self.assertIn("kein Dialog", data["kind"])
        for row in data["variants"]:
            self.assertTrue((ROOT / row["mp3"]).is_file())

    def test_alter_ego_manifest_has_six_existing_panels(self):
        path = ROOT / "productions" / "alter-egos" / "manifest.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(data["panels"]), 6)
        for row in data["panels"]:
            self.assertTrue((ROOT / row["preview"]).is_file())
            self.assertIn("kein finales", row["status"])


class MotionAndTransitionTests(unittest.TestCase):
    def test_sit_and_stand_keys(self):
        sit = motion.sit_down(0.0)
        self.assertEqual(sit.pose, "idle")
        stand = motion.stand_up(2.0)
        self.assertEqual(stand.pose, "idle")
        cycle = motion.locomotion(0.3, running=True)
        self.assertEqual(cycle.pose, "run")
        self.assertGreaterEqual(cycle.scale, 1.0)

    def test_series_ledger_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = SeriesLedger(Path(tmp) / "series.json")
            ledger.add(Episode("e1", "Test", "Kurzbeschreibung", ["Ralle hat Chips"]))
            self.assertEqual(ledger.continuity(), ["Ralle hat Chips"])
            with self.assertRaises(ValueError):
                ledger.add(Episode("e1", "Doppelt", "x"))

    def test_transition_frames_are_valid(self):
        real = Image.open(world_transition.REALISTIC)
        cartoon = Image.open(world_transition.CARTOON)
        first = world_transition.transition_frame(real, cartoon, 0.0)
        mid = world_transition.transition_frame(real, cartoon, 0.5)
        last = world_transition.transition_frame(real, cartoon, 1.0)
        self.assertEqual(first.size, (1080, 1920))
        self.assertNotEqual(mid.tobytes(), last.tobytes())


if __name__ == "__main__":
    unittest.main()
