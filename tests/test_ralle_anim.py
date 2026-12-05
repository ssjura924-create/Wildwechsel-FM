import os
import subprocess
import unittest
from pathlib import Path

from ralle_anim.config import PRODUCTIONS
from ralle_anim.studio import ffmpeg_bin
from ralle_anim.project import load_project
from ralle_anim.renderer import render_preview
from ralle_anim.web import _parse_direction


class DirectionTests(unittest.TestCase):
    def test_script_builds_shots_and_filters_missing_times(self):
        shots, gestures, expressions = _parse_direction(
            "SHOT 0-2 wide\nSHOT 2-5 close\nGESTURE 2 wave\nEXPRESSION 3 happy",
            duration=4,
        )
        self.assertEqual(len(shots), 1)
        self.assertEqual(shots[0].end, 2)
        self.assertEqual(gestures[0].pose, "wave")
        self.assertEqual(expressions[0].name, "happy")

    def test_empty_script_gets_default_shots(self):
        shots, _, _ = _parse_direction("", duration=15)
        self.assertEqual(len(shots), 4)
        self.assertAlmostEqual(shots[-1].end, 15)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = PRODUCTIONS / "technik-test-15s" / "project.json"
        if not path.is_file():
            raise unittest.SkipTest("Run the technical test once before render tests.")
        cls.project = load_project(path.parent)

    def test_preview_is_vertical_hd(self):
        output = self.project.base / "test-preview.jpg"
        render_preview(self.project, 0.8, output)
        from PIL import Image
        with Image.open(output) as image:
            self.assertEqual(image.size, (1080, 1920))
        output.unlink(missing_ok=True)


@unittest.skipUnless(os.environ.get("WILDWECHSEL_SLOW_TESTS") == "1", "slow MP4 export")
class VideoExportTests(unittest.TestCase):
    def test_final_mp4_exists_and_decodes(self):
        project = load_project(PRODUCTIONS / "technik-test-15s")
        for name in ("final.mp4", "final-branded.mp4"):
            path = project.base / name
            self.assertTrue(path.is_file())
            subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(path), "-f", "null", "-"],
                           check=True)


if __name__ == "__main__":
    unittest.main()
