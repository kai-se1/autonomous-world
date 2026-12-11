import unittest
from types import SimpleNamespace

import pygame

from autonomous_world.sideart import Scene, stew_steam


class StewSteamTests(unittest.TestCase):
    def test_wisps_are_transparent_and_animated(self):
        self.assertEqual(stew_steam(0).get_at((0, 0)).a, 0)
        self.assertNotEqual(pygame.image.tostring(stew_steam(0), "RGBA"),
                            pygame.image.tostring(stew_steam(5), "RGBA"))

    def test_only_filled_place_settings_animate(self):
        def scene_bytes(portions, frame):
            surface = pygame.Surface((120, 80))
            canvas = SimpleNamespace(iso=lambda cell, _: (45 + (cell[0] - 3) * 20, 50))
            world = SimpleNamespace(servings=portions, agents=[])
            corners = ((25, 17), (92, 40), (63, 57), (12, 37))
            Scene.draw_room_table(canvas, surface, world, corners, 1, frame)
            return [pygame.image.tostring(surface.subsurface((x, 13, 12, 28)), "RGB")
                    for x in (39, 59)]

        self.assertEqual(scene_bytes(0, 0), scene_bytes(0, 5))
        first, next_frame = scene_bytes(1, 0), scene_bytes(1, 5)
        self.assertNotEqual(first[0], next_frame[0])
        self.assertEqual(first[1], next_frame[1])
        both, both_next = scene_bytes(2, 0), scene_bytes(2, 5)
        self.assertNotEqual(both[1], both_next[1])
