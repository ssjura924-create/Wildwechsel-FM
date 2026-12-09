import hashlib
import json
import unittest
from pathlib import Path

from ralle_anim.film_koerperkontakt import DURATION, OUT_SIZE, frame_at

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "productions" / "ralle-koerperkontakt"


class KoerperkontaktTest(unittest.TestCase):
    def test_frame_size_and_key_scenes(self):
        self.assertEqual(frame_at(0.5).size, OUT_SIZE)
        self.assertEqual(frame_at(3.0).size, OUT_SIZE)
        self.assertEqual(frame_at(9.7).size, OUT_SIZE)
        self.assertEqual(frame_at(18.5).size, OUT_SIZE)

    def test_duration_and_delivery_hashes(self):
        self.assertEqual(DURATION, 22.0)
        meta = json.loads((PROJECT / "production.json").read_text(encoding="utf-8"))
        for item in meta["outputs"].values():
            path = ROOT / item["path"]
            if not path.is_file():
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, item["sha256"], path)


if __name__ == "__main__":
    unittest.main()
