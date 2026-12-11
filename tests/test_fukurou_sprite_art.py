"""Deterministic checks for the optional legacy-compatible owl sprite renderer."""
import importlib.util
from pathlib import Path
import unittest

import pygame

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fukurou_for_test", ROOT / "fukurou_no_sato.py")
game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game)


class OwlSpriteArtTest(unittest.TestCase):
    def test_atlases_and_expression_pixels(self):
        for stage, size, scale in (("chick", 144, 3), ("adult", 192, 4)):
            sheet = game._owl_atlas(stage)
            self.assertEqual(sheet.get_size(), (192, 144))
            self.assertEqual(sheet.get_at((0, 0)).a, 0)
            for fx in range(4):
                images = [game._owl_sprite(stage, fx, mood) for mood in ("open", "blink", "happy")]
                for image in images:
                    self.assertEqual(image.get_size(), (size, size))
                    self.assertEqual(image.get_bounding_rect().bottom, 45 * scale)
                self.assertEqual(len({pygame.image.tobytes(image, "RGBA") for image in images}), 3)
            self.assertNotEqual(pygame.image.tobytes(game._owl_sprite(stage, 0, "open"), "RGBA"),
                                pygame.image.tobytes(game._owl_sprite(stage, 2, "open"), "RGBA"))

    def test_other_life_stages_keep_the_existing_art(self):
        self.assertIsNone(game._owl_sprite("egg", 0, "open"))
        self.assertIsNone(game._owl_sprite("fledgling", 0, "open"))

    def test_game_draw_owl_reacts_to_blink_and_pet(self):
        for stage in ("chick", "adult"):
            state = game.Game(fresh=True, stage=stage)
            outcomes = []
            for tilt, blink in ((0, 0), (0, 1), (.9, 0)):
                state.head_tilt, state.blinking = tilt, blink
                canvas = pygame.Surface((game.WIDTH, game.HEIGHT), pygame.SRCALPHA)
                state.draw_owl(canvas)
                outcomes.append(pygame.image.tobytes(canvas, "RGBA"))
            self.assertEqual(len(set(outcomes)), 3)

if __name__ == "__main__":
    unittest.main()
