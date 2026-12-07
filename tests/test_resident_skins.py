import tempfile
import unittest
from pathlib import Path

import pygame

from autonomous_world.resident_skins import ResidentSkins


class ResidentSkinTests(unittest.TestCase):
    def test_sheet_maps_direction_frame_and_resident(self):
        with tempfile.TemporaryDirectory() as folder:
            sheet = pygame.Surface((128, 192), pygame.SRCALPHA)
            sheet.fill((230, 25, 88, 255), (64, 48, 32, 48))
            pygame.image.save(sheet, Path(folder) / '1-idle.png')
            skins = ResidentSkins.load(folder)
            self.assertEqual(skins.frame(1, 'idle', 'left', 6).get_at((0, 0)),
                             (230, 25, 88, 255))
            self.assertEqual(skins.frame(1, 'idle', 'right', 2).get_at((0, 0)).a, 0)
            self.assertIsNone(skins.frame(0, 'idle', 'left', 2))
            self.assertIsNone(skins.frame(1, 'gather', 'left', 2))

    def test_bad_dimensions_and_empty_directory_give_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'PNG'):
                ResidentSkins.load(folder)
            pygame.image.save(pygame.Surface((32, 48), pygame.SRCALPHA),
                              Path(folder) / '0-idle.png')
            with self.assertRaisesRegex(ValueError, '128×192'):
                ResidentSkins.load(folder)
