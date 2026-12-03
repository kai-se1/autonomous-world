import os
import unittest
from copy import deepcopy
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame

from autonomous_world.sideview import SideApp
from autonomous_world.sideworld import WINTER_FEATURES, SideWorld


class WinterTerrainTests(unittest.TestCase):
    def test_features_fit_the_walkable_shelves(self):
        world = SideWorld()
        half_widths = dict(pond=28, drift=14, boulder=11, snag=11.5, reeds=6)
        self.assertEqual({kind for _, kind in WINTER_FEATURES}, set(half_widths))
        self.assertEqual(world.route_outside(0, 191), list(range(1, 192)))
        for x, kind in WINTER_FEATURES:
            with self.subTest(x=x, kind=kind):
                radius = half_widths[kind] / 16
                left, right = x - radius, x + radius
                self.assertTrue(0 <= left < right < world.width - 1)
                self.assertFalse(left <= 107 and right >= 92)
                self.assertFalse(left < 81 and right > 69)
                self.assertEqual(world.ground(int(x)), world.surface(left))
                self.assertEqual(world.surface(left), world.surface(right))
                for resource in world.resources:
                    self.assertFalse(left <= resource['x'] + .5 <= right)

    def test_each_feature_is_visible_in_day_and_night_without_changing_state(self):
        world = SideWorld()
        app = SideApp(world, audio=False)
        self.addCleanup(app.close)
        for tick in (0, 700):
            world.tick = tick
            state = deepcopy(world.state())
            app.render()
            with_features = app.canvas.copy()
            with patch('autonomous_world.sideart.WINTER_FEATURES', ()):
                app.scene.terrain_key = None
                app.render()
            for x, kind in WINTER_FEATURES:
                if 65 <= x <= 90:
                    with self.subTest(tick=tick, kind=kind):
                        px, py = app.scene.project(x, world.surface(x))
                        box = pygame.Rect(round(px) - 5, round(py) - 40, 10, 43)
                        self.assertNotEqual(pygame.image.tostring(with_features.subsurface(box), 'RGB'),
                                            pygame.image.tostring(app.canvas.subsurface(box), 'RGB'))
            self.assertEqual(world.state(), state)
            app.scene.terrain_key = None
