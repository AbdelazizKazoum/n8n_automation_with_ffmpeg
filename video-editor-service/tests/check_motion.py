"""Approved motion parity, render metadata and fallback contracts; no saved assets."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch

from PIL import Image, ImageChops
from editor import animation_mode, preview
from studio.hosts import expression
from studio.motion import conversation_pose, mouth_at, prepare
from studio.performance import act


def line(speaker=0, **extra):
    return dict(type="listen", podcast=True, duration=3, speaker=speaker, shot="studio",
                fr="Bonjour.", en="Hello.", mouth=[[0, "soft"]], beats=[0], **extra)


class Motion(TestCase):
    def test_parity_with_approved_javascript_reference(self):
        fixture = json.loads(Path("tests/fixtures/approved-motion.json").read_text())
        for case in fixture["cases"]:
            for right in (0, 1):
                pose = conversation_pose(case["now"], case["level"], case["info"], right, case["previous"])
                for key, expected in case["poses"][right].items():
                    if isinstance(expected, bool):
                        self.assertIs(pose[key], expected)
                    else:
                        self.assertAlmostEqual(pose[key], expected, places=12)

    def test_turns_span_caption_chunks_but_stop_at_exercises(self):
        scenes = [line(), line(), line(1), dict(type="practice", duration=3), line(1)]
        parts = [(s, [.4]*90) for s in scenes]
        snapshot = deepcopy(parts)
        result = prepare(parts, "natural")
        self.assertEqual(parts, snapshot)
        first, second, third, exercise, last = [s for s, _ in result]
        self.assertIs(first["_animation_info"]["turn"], second["_animation_info"]["turn"])
        self.assertEqual(first["_animation_info"]["turn"]["end"], 6)
        self.assertEqual(third["_animation_info"]["turn"]["start"], 6)
        self.assertIs(third["_animation_previous"], second["_animation_info"])
        self.assertNotIn("_animation", exercise)
        self.assertIsNone(last["_animation_previous"])
        self.assertEqual(last["_animation_info"]["turn"]["start"], 12)
        self.assertEqual(first["_animation_levels"], [.4]*90)

    def test_visual_envelope_crosses_caption_and_worker_boundaries(self):
        parts = [(line(_animation_raw_levels=[0]*90), [1]*90),
                 (line(1, _animation_raw_levels=[1]*90), [1]*90)]
        result = prepare(parts, "natural")
        self.assertAlmostEqual(result[0][0]["_animation_levels"][-1], 1/3)
        self.assertAlmostEqual(result[1][0]["_animation_levels"][0], 2/3)
        self.assertNotIn("_animation_raw_levels", result[0][0])
        self.assertIn("_animation_raw_levels", parts[0][0])
        self.assertIs(result[0][1], parts[0][1])

    def test_classic_fallback_has_no_natural_metadata(self):
        source = line(_animation="natural", _animation_raw_levels=[0]*90)
        scene = prepare([(source, [0]*90)], "classic")[0][0]
        self.assertNotIn("_animation", scene)
        self.assertNotIn("_animation_raw_levels", scene)
        image = Image.new("RGB", (1920, 794))
        with patch("studio.natural.act") as natural:
            act(image, 0, scene, 1, 1, .2, False, False)
            natural.assert_not_called()
            scene["_animation"] = "natural"
            act(image, 0, scene, 1, 1, .2, False, False)
            natural.assert_called_once()
        # Explicit scene types outside podcast dialogue stay on the old path.
        with patch("studio.natural.act") as natural:
            scene.update(podcast=False)
            act(image, 0, scene, 1, 1, .2, False, False)
            natural.assert_not_called()

    def test_gradual_blinks_leave_glasses_rigid(self):
        opened = expression(1, False, 0, 6, True, 1, True)
        half = expression(1, False, 0, 6, True, .5, True)
        # Convert RGB: ImageChops RGBA bbox also tests alpha, identical on many paths.
        box = ImageChops.difference(opened.convert("RGB"), half.convert("RGB")).getbbox()
        self.assertIsNotNone(box)
        self.assertGreaterEqual(box[1], 40)
        self.assertLessEqual(box[3], 94)

    def test_mode_validation_and_preview(self):
        with patch.dict("os.environ", {"PODCAST_ANIMATION": "classic"}):
            self.assertEqual(animation_mode(), "classic")
        with patch.dict("os.environ", {"PODCAST_ANIMATION": "bad"}):
            with self.assertRaisesRegex(ValueError, "natural or classic"):
                animation_mode()
        with patch.dict("os.environ", {"PODCAST_ANIMATION": "natural"}):
            result = preview({})
            self.assertEqual(result.media_type, "image/jpeg")
            self.assertGreater(len(result.body), 10000)

    def test_cues_interpolate_at_saved_boundaries(self):
        scene = dict(mouth=[[0, "soft"], [.5, "shut"], [.8, "round"]])
        self.assertEqual(mouth_at(scene, .4)[1], "soft")
        previous, shape, mix = mouth_at(scene, .5)
        self.assertEqual((previous, shape), ("soft", "shut"))
        self.assertTrue(0 < mix < 1)
        self.assertEqual(mouth_at(scene, .9)[1:], ("round", 1))


main()
