import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from ralle_anim.config import ASSETS
from ralle_anim.errors import ProjectError
from ralle_anim.layers import LayerRig, render_layer_frame
from ralle_anim.config import PRODUCTIONS
from ralle_anim.project import Project, Shot, default_layer_project, load_project
from ralle_anim.renderer import render_frame
from ralle_anim.web import Upload, _parse_visemes, create_project


class LayerImportTests(unittest.TestCase):
    def test_original_reference_can_be_a_full_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            rig_dir = Path(tmp)
            reference = ASSETS / "reference" / "ralle-front.png"
            shutil.copy2(reference, rig_dir / "base.png")
            rig = LayerRig.load(rig_dir)
            self.assertEqual(rig.base.name, "base")
            self.assertFalse(rig.split)
            frame = rig.render_native(type("P", (), {"gestures": [], "expression_cues": [], "mouth_cues": []})(), 0.5)
            self.assertEqual(frame.mode, "RGBA")
            self.assertIsNotNone(frame.getbbox())

    def test_body_head_rig_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            rig_dir = Path(tmp)
            reference = ASSETS / "reference" / "ralle-front.png"
            shutil.copy2(reference, rig_dir / "body.png")
            shutil.copy2(reference, rig_dir / "head.png")
            rig = LayerRig.load(rig_dir)
            self.assertTrue(rig.split)
            self.assertIn("head", rig.layers)

    def test_missing_base_refuses_substitute(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ProjectError):
                LayerRig.load(tmp)

    def test_layer_project_without_base_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "rig").mkdir()
            (base / "background.png").write_bytes(b"not an image")
            project = Project(
                id="missing-base",
                title="missing",
                base=base,
                background=base / "background.png",
                layer_dir=base / "rig",
                character_reference=ASSETS / "reference" / "ralle-front.png",
                shots=[Shot(0, 1, "wide")],
                duration=1.0,
            )
            with self.assertRaises(ProjectError):
                project.validate()


class LayerRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path("productions/layer-import-test/project.json")
        if not path.is_file():
            cls.project = default_layer_project()
        else:
            from ralle_anim.project import load_project
            cls.project = load_project(path.parent)

    def test_layer_frame_is_vertical_hd_and_changes_over_time(self):
        first = render_frame(self.project, 0.5)
        second = render_frame(self.project, 2.6)
        self.assertEqual(first.size, (1080, 1920))
        self.assertEqual(second.size, (1080, 1920))
        self.assertNotEqual(first.tobytes(), second.tobytes())

    def test_layer_preview_uses_original_reference(self):
        self.assertTrue((ASSETS / "reference" / "ralle-front.png").is_file())
        self.assertEqual(self.project.character_reference.name, "ralle-front.png")


class LayerUploadTests(unittest.TestCase):
    def test_viseme_direction_is_parsed_without_dialogue(self):
        cues = _parse_visemes("VISEME 1.2 A\nMUND 1.5 M\nVISEME 99 O", 4.0)
        self.assertEqual([(c.time, c.name) for c in cues], [(1.2, "a"), (1.5, "m")])

    def test_mobile_upload_builds_a_layer_project(self):
        reference = ASSETS / "reference" / "ralle-front.png"
        background = ASSETS / "backgrounds" / "radio-studio.png"
        files = {
            "background": [Upload("background.png", background.read_bytes())],
            "reference": [Upload("ralle-front.png", reference.read_bytes())],
            "rig": [
                Upload("base.png", reference.read_bytes()),
                Upload("head.png", reference.read_bytes()),
            ],
        }
        fields = {"title": "Layer Upload Test", "duration": "4", "format": "9:16"}
        result = create_project(fields, files, produce_now=False)
        project = load_project(PRODUCTIONS / result["id"])
        try:
            self.assertIsNotNone(project.layer_dir)
            self.assertTrue((project.path(project.layer_dir) / "base.png").is_file())
            self.assertTrue((project.path(project.layer_dir) / "head.png").is_file())
        finally:
            import shutil
            shutil.rmtree(project.base, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
