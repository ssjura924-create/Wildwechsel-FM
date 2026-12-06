import shutil
import tempfile
import unittest
from pathlib import Path

from ralle_anim.layers import LayerRig
from ralle_anim.project import MouthCue
from ralle_anim.config import ASSETS
from ralle_anim.sheets import expression_heads, mouth_shapes


class MouthAssetTests(unittest.TestCase):
    def test_all_visemes_are_transparent_layers(self):
        shapes = mouth_shapes()
        self.assertEqual(set(shapes), {"rest", "a", "e", "i", "o", "u", "m", "f", "l"})
        for image in shapes.values():
            self.assertEqual(image.mode, "RGBA")
            self.assertIsNotNone(image.getbbox())
            self.assertEqual(image.getchannel("A").getextrema()[0], 0)
        self.assertGreater(shapes["a"].height, shapes["rest"].height)

    def test_expression_heads_share_canvas_and_are_transparent(self):
        heads = expression_heads()
        sizes = {image.size for image in heads.values()}
        self.assertEqual(len(sizes), 1)
        for image in heads.values():
            self.assertEqual(image.mode, "RGBA")
            self.assertIsNotNone(image.getbbox())
            self.assertEqual(image.getchannel("A").getextrema()[0], 0)


class MouthOverlayTests(unittest.TestCase):
    def test_only_open_vowels_are_overlaid(self):
        with tempfile.TemporaryDirectory() as tmp:
            rig_dir = Path(tmp)
            shutil.copy2(ASSETS / "reference" / "ralle-front.png", rig_dir / "base.png")
            expression_heads()["neutral"].save(rig_dir / "head.png")
            for name in ("a", "m"):
                mouth_shapes()[name].save(rig_dir / f"mouth-{name}.png")
            rig = LayerRig.load(rig_dir)
            project = type("P", (), {"mouth_cues": [MouthCue(0.0, "a", 0.0), MouthCue(1.0, "m", 0.0)]})()
            self.assertIsNotNone(rig._mouth_at(project, 0.5))
            self.assertIsNone(rig._mouth_at(project, 1.5))


if __name__ == "__main__":
    unittest.main()
