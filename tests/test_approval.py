import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ApprovalLockTests(unittest.TestCase):
    def test_approved_files_match_hashes(self):
        lock = json.loads((ROOT / "assets/ralle/approval.json").read_text())
        self.assertEqual(lock["cartoon_status"], "approved")
        self.assertEqual(lock["realistic_status"], "not-approved")
        for entry in lock["files"]:
            path = ROOT / entry["path"]
            self.assertTrue(path.is_file(), entry["path"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, entry["sha256"], entry["path"])


if __name__ == "__main__":
    unittest.main()
