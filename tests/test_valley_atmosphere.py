import unittest

import pygame

from autonomous_world.valley_atmosphere import ridge_surface, window_light


class ValleyAtmosphereTests(unittest.TestCase):
    def test_ridge_facets_are_world_aligned_as_camera_pans(self):
        first = pygame.Surface((180, 100))
        second = first.copy()
        def ridge(x):
            return 40 + 10 * ((x % 72) // 12)

        ridge_surface(first, ridge, 0, 0, (70, 100, 112), .8)
        ridge_surface(second, lambda x: ridge(x + 12), 12, 0, (70, 100, 112), .8)
        self.assertEqual(first.get_at((88, 20)), (0, 0, 0, 255))
        self.assertEqual(first.get_at((88, 96)), (70, 100, 112, 255))
        self.assertEqual(
            pygame.image.tostring(first.subsurface((40, 0, 95, 100)), "RGB"),
            pygame.image.tostring(second.subsurface((28, 0, 95, 100)), "RGB"),
        )

    def test_window_light_is_local_and_changes_with_time(self):
        day = pygame.Surface((180, 100))
        day.fill((100, 90, 80))
        night = day.copy()
        def project(x, y):
            return 80 + 10 * (x - y), 20 + 5 * (x + y)

        window_light(day, project, 2, False)
        window_light(night, project, 2, True)
        center = tuple(map(round, project(2.75, 2)))
        self.assertGreater(day.get_at(center).r, night.get_at(center).r)
        self.assertGreater(night.get_at(center).b, day.get_at(center).b)
        self.assertEqual(day.get_at((0, 0)), (100, 90, 80, 255))
        self.assertEqual(night.get_at((0, 0)), (100, 90, 80, 255))
