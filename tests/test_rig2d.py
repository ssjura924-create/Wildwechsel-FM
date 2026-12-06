import unittest

from ralle_anim.rig2d import RigPose, load_rig
from ralle_anim.tv_transition import frame_at


class Rig2DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rig = load_rig()

    def test_all_approved_parts_are_loaded(self):
        self.assertEqual(len(self.rig.heads), 9)
        self.assertEqual(len(self.rig.mouths), 9)
        for name in ("body", "arm-left", "arm-right", "leg-left", "leg-right", "tail"):
            self.assertIn(name, self.rig.parts)

    def test_walk_cycle_moves_limbs(self):
        first = self.rig.render(self.rig.walk_pose(0.0))
        second = self.rig.render(self.rig.walk_pose(1.57))
        self.assertEqual(first.size, (720, 1000))
        self.assertNotEqual(first.tobytes(), second.tobytes())

    def test_viseme_changes_mouth(self):
        closed = self.rig.render(RigPose(head="smug", mouth="rest"))
        open_a = self.rig.render(RigPose(head="smug", mouth="a"))
        self.assertNotEqual(closed.tobytes(), open_a.tobytes())

    def test_transition_frame_is_vertical_hd(self):
        frame = frame_at(2.0)
        self.assertEqual(frame.size, (1080, 1920))
        self.assertEqual(frame.mode, "RGB")


if __name__ == "__main__":
    unittest.main()
