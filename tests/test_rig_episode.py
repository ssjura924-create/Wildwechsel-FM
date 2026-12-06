import unittest

from ralle_anim.egos import EGOS
from ralle_anim.rig2d import RigPose, load_rig
from ralle_anim.rig_episode import DEFAULT_SCRIPT, parse_script


class RigEpisodeTests(unittest.TestCase):
    def test_default_script_has_beats_and_title(self):
        script = parse_script(DEFAULT_SCRIPT)
        self.assertEqual(script.title, "Kaffee und Kontaktprobleme")
        self.assertEqual(len(script.beats), 5)
        self.assertEqual(script.beats[0].ego, "klassisch")
        self.assertEqual(script.beats[-1].text, "Wildwechsel FM. Bleibt dran.")

    def test_ego_and_gesture_cues(self):
        script = parse_script("EGO forscher\nLINE Bitte polieren!\nGESTURE point\n")
        self.assertEqual(script.beats[0].ego, "forscher")
        self.assertEqual(script.beats[0].gesture, "point")

    def test_unknown_ego_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_script("EGO alien\nLINE Hallo.\n")

    def test_empty_script_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_script("# nur ein Kommentar\n")

    def test_all_six_egos_have_voice_and_portrait(self):
        self.assertEqual(len(EGOS), 6)
        for ego in EGOS.values():
            self.assertTrue(ego.voice_filter)
            self.assertTrue(ego.portrait.name.endswith(".jpg"))

    def test_blink_changes_the_approved_head(self):
        rig = load_rig()
        open_eye = rig.render(RigPose(head="smug", blink=0.0))
        blink = rig.render(RigPose(head="smug", blink=1.0))
        self.assertNotEqual(open_eye.tobytes(), blink.tobytes())


if __name__ == "__main__":
    unittest.main()
