import json
import os
import tempfile
import unittest
from pathlib import Path
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
from autonomous_world.construction import new_world, BLUEPRINTS
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save
from autonomous_world.model import World
from autonomous_world.pixelart import person, icon
from autonomous_world.building_art import structure
from autonomous_world.ui import ObserverApp


class BuildingRenderingTests(unittest.TestCase):
    def test_stages_and_work_frames_have_distinct_pixels(self):
        for kind in BLUEPRINTS:
            images = [pygame.image.tostring(structure(kind,s),'RGBA') for s in range(5)]
            self.assertGreaterEqual(len(set(images)),3)
        for active in ('build','plan_build'):
            self.assertGreater(len({pygame.image.tostring(person(0,active,'down',f),'RGBA') for f in range(4)}),1)
        self.assertNotEqual(pygame.image.tostring(icon('build'),'RGBA'),pygame.image.tostring(icon('plan_build'),'RGBA'))

    def test_building_ui_readonly_click_journal_and_legacy_load(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            w = new_world(42,32,4)
            Simulation(w).step(250)
            app = ObserverApp(w,root/'save.json',root/'settings.json')
            try:
                before = json.dumps(w.state(),sort_keys=True)
                app.render()
                self.assertIn('tab:buildings',app.controls)
                p = next(iter(w.village.projects.values()))
                app.command('project:'+str(p['id']))
                app.render()
                self.assertEqual(app.tab,'buildings')
                app.command('build_view')
                app.render()
                app.toggle_overview()
                app.render()
                self.assertEqual(before,json.dumps(w.state(),sort_keys=True))
                classic = World(1,32,4)
                Simulation(classic).step(20)
                old_agents = json.dumps(classic.state()['agents'])
                save(classic,root/'save.json')
                app.file_action('load')
                self.assertIsNotNone(app.world.village)
                self.assertEqual(json.dumps(app.world.state()['agents']),old_agents)
                app.render()
            finally:
                app.close()
