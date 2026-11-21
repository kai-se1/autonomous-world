"""Ver.4 Stage 1 framing/overview regressions, without changing the old 30."""
import json
import os
import tempfile
import unittest
from pathlib import Path
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
from autonomous_world.model import World
from autonomous_world.ui import ObserverApp
from autonomous_world.viewstate import Camera, close_zoom, load_framing, resident_focus
from autonomous_world.world_renderer import terrain_variant
from autonomous_world.pixelart import tile


class StageOneTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.world = World(42)
        self.app = ObserverApp(self.world,self.root/'save.json',self.root/'settings.json')

    def tearDown(self):
        self.app.close()
        self.temp.cleanup()

    def test_initial_framing_contains_twenty_to_twenty_five_tiles_and_ten_people(self):
        for width in (700,960,1200,1520):
            self.assertTrue(20 <= width/close_zoom(width) <= 25)
        self.assertTrue(20 <= self.app.viewport.width/self.app.camera.zoom <= 25)
        self.assertEqual((self.app.camera.x,self.app.camera.y),resident_focus(self.world.agents,128))
        self.app.render()
        self.assertEqual(len(self.app.renderer.hitboxes),10)
        # Actual shared positions remain shared; show one honest overlay rather
        # than a column of ten detached tools. Selection gets visual priority.
        for a in self.world.agents:
            a.pos = (64,64)
            a.action = dict(kind='gather',path=[],resource='wood')
        self.app.selected = 4
        before = json.dumps(self.world.state())
        self.app.render()
        self.assertEqual(set(self.app.last_icons),{4})
        self.assertEqual(len(self.app.overlay_groups[4]),10)
        self.assertEqual(before,json.dumps(self.world.state()))

    def test_focus_uses_largest_group_without_touching_agents(self):
        for i,a in enumerate(self.world.agents):
            a.pos = (10+i%3,12+i//3) if i < 8 else (110,110)
        before = json.dumps(self.world.state())
        x,y = resident_focus(self.world.agents,128)
        self.assertLess(x,15)
        self.assertLess(y,17)
        self.assertEqual(before,json.dumps(self.world.state()))
        self.assertEqual(resident_focus([],128),(64,64))

    def test_old_settings_migrate_but_flags_and_world_schema_stay_compatible(self):
        path = self.root/'legacy.json'
        path.write_text('{"zoom":32,"icons":false,"names":false}',encoding='utf8')
        other = ObserverApp(self.world,settings_path=path)
        try:
            self.assertEqual(other.camera.zoom,44)
            self.assertFalse(other.settings['icons'])
            self.assertFalse(other.settings['names'])
            other.camera.set_zoom(60,(300,300))
            other.toggle_overview()
        finally:
            other.close()
        self.assertEqual(load_framing(path,960),60)
        self.assertEqual(json.loads(path.read_text())['framing']['version'],4)
        self.assertNotIn('framing',self.world.state())
        self.assertEqual(self.world.state()['version'],1)

    def test_entire_world_fits_and_map_is_cached_readonly(self):
        self.app.toggle_overview()
        camera = self.app.camera
        self.assertTrue(camera.overview)
        self.assertEqual(camera.zoom,6)
        left,top = camera.project((0,0))
        right,bottom = camera.project((128,128))
        self.assertGreaterEqual(left,0)
        self.assertGreaterEqual(top,0)
        self.assertLessEqual(right,self.app.viewport.width)
        self.assertLessEqual(bottom,self.app.viewport.height)
        before = json.dumps(self.world.state())
        self.app.render()
        self.app.render()
        self.assertEqual(self.app.renderer.overview_builds,1)
        self.assertEqual(len(self.app.renderer.hitboxes),10)
        self.assertFalse(self.app.last_icons)
        self.assertFalse(self.app.last_bubbles)
        self.assertEqual(before,json.dumps(self.world.state()))

    def test_overview_roundtrip_and_wheel_keep_detail_usable(self):
        original = self.app.camera.x,self.app.camera.y,self.app.camera.zoom
        self.app.toggle_overview()
        self.app.toggle_overview()
        self.assertEqual(original,(self.app.camera.x,self.app.camera.y,self.app.camera.zoom))
        self.app.toggle_overview()
        self.app.handle(pygame.event.Event(pygame.MOUSEWHEEL,y=1,pos=(300,300)))
        self.assertFalse(self.app.camera.overview)
        self.assertEqual(self.app.camera.zoom,original[2]+4)
        self.app.toggle_overview()
        self.app.select(9,center=True)
        self.assertFalse(self.app.camera.overview)
        self.assertEqual(self.app.selected,9)

    def test_click_land_from_overview_centers_detail_on_clicked_tile(self):
        self.app.toggle_overview()
        self.app.render()
        local = self.app.camera.project((30,40))
        pos = round(local[0]),round(local[1])+self.app.viewport.y
        self.app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos))
        self.assertFalse(self.app.camera.overview)
        self.assertAlmostEqual(self.app.camera.x,30,delta=.2)
        self.assertAlmostEqual(self.app.camera.y,40,delta=.2)

    def test_overview_resize_focus_and_follow_controls(self):
        self.app.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_m))
        self.app.handle(pygame.event.Event(pygame.VIDEORESIZE,w=1100,h=760))
        self.assertEqual(self.app.camera.zoom,5)
        self.app.command('toggle:follow')
        self.assertFalse(self.app.camera.overview)
        self.assertTrue(self.app.settings['follow'])
        self.app.command('focus')
        self.assertFalse(self.app.settings['follow'])
        expected = resident_focus(self.world.agents,128)
        self.assertEqual((self.app.camera.x,self.app.camera.y),expected)

    def test_terrain_variants_are_deterministic_and_sparse_not_collision_data(self):
        before = json.dumps(self.world.state())
        first = [terrain_variant(x,y,42) for y in range(32) for x in range(32)]
        self.assertEqual(first,[terrain_variant(x,y,42) for y in range(32) for x in range(32)])
        self.assertLess(sum(v>=3 for v in first)/len(first),.1)
        self.assertGreater(len(set(first)),4)
        self.assertNotEqual(pygame.image.tostring(tile('grass',4),'RGBA'),pygame.image.tostring(tile('grass',5),'RGBA'))
        self.app.render()
        self.assertEqual(before,json.dumps(self.world.state()))

    def test_invalid_framing_falls_back_and_does_not_persist_overview_zoom(self):
        path = self.root/'settings.json'
        for data in ('null','[]','{"framing": []}','{"framing":{"version":4,"detail_zoom":true}}'):
            path.write_text(data,encoding='utf8')
            self.assertEqual(load_framing(path,960),44)
        self.app.toggle_overview()
        self.app.close()
        self.assertEqual(load_framing(path,960),44)
        self.assertEqual(json.loads(path.read_text())['zoom'],44)
