import json
import os
import tempfile
import unittest
from pathlib import Path
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
from autonomous_world.model import World
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save, load
from autonomous_world.ui import ObserverApp
from autonomous_world.pixelart import person, icon, tile, tree, Art
from autonomous_world.presentation import activity
from autonomous_world.viewstate import place_bubble


def pixels(s):
    return pygame.image.tostring(s,'RGBA')


class RenderingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.world = World(42,32)
        self.app = ObserverApp(self.world,self.root/'world.json',self.root/'settings.json')

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def click(self,key):
        self.app.render()
        self.app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=self.app.controls[key].center))

    def test_ten_unique_sprites_and_animated_actions_all_directions(self):
        self.assertEqual(len({pixels(person(i)) for i in range(10)}),10)
        for active in ('idle','move','gather','eat','rest','greet','explore'):
            with self.subTest(active=active):
                self.assertGreater(len({pixels(person(0,active,'down',f)) for f in range(4)}),1)
        self.assertEqual(len({pixels(person(0,'move',d,1)) for d in ('up','down','left','right')}),4)
        self.assertEqual(person(0).get_size(),(32,48))
        self.assertEqual(tile().get_size(),(32,32))

    def test_moods_water_and_resource_decor_visually_differ(self):
        self.assertEqual(len({pixels(person(0,mood=m)) for m in ('normal','happy','hungry','sleepy')}),4)
        self.assertNotEqual(pixels(tile('water',0,15,0)),pixels(tile('water',0,15,1)))
        self.assertNotEqual(pixels(tree(0,True)),pixels(tree(0,False)))
        self.assertEqual(len({pixels(icon(k)) for k in ('move','gather','eat','rest','greet','explore')}),6)

    def test_nearest_neighbour_and_cache_reuse(self):
        art = Art()
        source = person(0)
        enlarged = art.scale('test',source,64)
        self.assertIs(enlarged,art.scale('test',source,64))
        self.assertEqual(enlarged.get_size(),(64,96))
        colors = {source.get_at((x,y))[:] for y in range(48) for x in range(32)}
        self.assertTrue(all(enlarged.get_at((x,y))[:] in colors for y in range(96) for x in range(64)))

    def test_render_is_readonly_visible_only_and_culls_offscreen(self):
        self.app.world.agents[-1].pos = (0,0)
        before = json.dumps(self.world.state(),sort_keys=True)
        self.app.camera.zoom = 48
        self.app.render()
        self.assertEqual(json.dumps(self.world.state(),sort_keys=True),before)
        self.assertLess(self.app.renderer.visible_tiles,self.world.size**2)
        self.assertNotIn(9,self.app.renderer.anchors)
        self.assertNotIn(9,self.app.last_icons)

    def test_selection_list_follow_pan_zoom_reset_and_toggles(self):
        self.app.render()
        a = self.world.agents[0]
        # Click near the feet: correct resident hitbox, not a ground tile.
        box = self.app.renderer.hitboxes[a.id]
        pos = (box.centerx,box.bottom-3)
        expected = self.app.renderer.pick(pos)
        self.app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos))
        self.assertEqual(self.app.selected,expected)
        self.click('tab:residents')
        self.click('resident:9')
        self.assertEqual(self.app.selected,9)
        self.click('toggle:follow')
        self.assertTrue(self.app.settings['follow'])
        self.app.camera.x -= 4
        old = self.app.camera.x
        self.app.paused = True
        self.app.update(.1)
        self.assertGreater(self.app.camera.x,old)
        self.app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=3,pos=(200,200)))
        self.app.handle(pygame.event.Event(pygame.MOUSEMOTION,rel=(40,20),pos=(240,220)))
        self.assertFalse(self.app.settings['follow'])
        self.app.handle(pygame.event.Event(pygame.MOUSEBUTTONUP,button=3,pos=(240,220)))
        old = self.app.camera.zoom
        self.app.handle(pygame.event.Event(pygame.MOUSEWHEEL,y=1,pos=(300,300)))
        self.assertEqual(self.app.camera.zoom,old+4)
        self.click('reset')
        self.assertEqual((self.app.camera.x,self.app.camera.y),(16,16))
        for flag in ('icons','bubbles','names','fps','logs'):
            self.click('toggle:'+flag)
            self.assertFalse(self.app.settings[flag])

    def test_icons_speech_follow_actual_stage_and_can_be_hidden(self):
        a = self.world.agents[0]
        a.action = dict(kind='gather',path=[(0,0)],resource='wood')
        self.app.render()
        self.assertEqual(self.app.last_icons[a.id],'move')
        a.action['path'].clear()
        self.app.observer.update_bubbles(self.world,1)
        self.app.render()
        self.assertEqual(self.app.last_icons[a.id],'gather')
        self.assertFalse(any(r.colliderect(n) for r in self.app.last_icon_boxes.values() for n in self.app.last_names.values()))
        self.assertTrue(any(i==0 and '木材' in text for i,_,text in self.app.last_bubbles))
        self.assertEqual(len(self.app.last_bubbles),1)
        self.app.command('toggle:icons')
        self.app.command('toggle:bubbles')
        self.app.render()
        self.assertFalse(self.app.last_icons)
        self.assertFalse(self.app.last_bubbles)

    def test_bubble_bounds_and_collision_avoidance(self):
        viewport = pygame.Rect(0,86,960,782)
        occupied = []
        for anchor in ((0,90),(959,90),(480,400),(480,400)):
            box = place_bubble(anchor,(180,36),viewport,occupied)
            self.assertIsNotNone(box)
            self.assertTrue(viewport.contains(box))
        for i,r in enumerate(occupied):
            self.assertFalse(any(r.colliderect(other) for other in occupied[i+1:]))

    def test_save_load_old_v1_schema_no_appearance_and_no_display_fields(self):
        Simulation(self.world).step(30)
        self.app.file_action('save')
        data = json.loads((self.root/'world.json').read_text(encoding='utf8'))
        self.assertEqual(data['version'],1)
        self.assertNotIn('appearance',data['agents'][0])
        self.assertNotIn('settings',data)
        self.app.file_action('load')
        self.assertEqual(data,json.loads(json.dumps(self.app.world.state())))
        self.app.render()
        self.assertEqual(len(self.app.renderer.hitboxes),10)
        self.assertFalse((self.root/'settings.json').exists())

    def test_ui_steps_match_headless_at_all_speeds(self):
        expected = World(42,32)
        Simulation(expected).step(80)
        state = json.dumps(expected.state(),sort_keys=True)
        for speed in (1,5,20):
            self.app.file_action('save')
            w = World(42,32)
            self.app.world,self.app.sim = w,Simulation(w)
            from autonomous_world.viewstate import Observer
            self.app.observer = Observer(w)
            self.app.speed = speed
            self.app.accumulator = 0
            for _ in range(80):
                self.app.update(.25/speed)
            self.app.render()
            self.assertEqual(json.dumps(w.state(),sort_keys=True),state)

    def test_tabs_filters_resize_and_pause(self):
        for _ in range(30):
            self.app.update(.25)
        for tab in ('status','history','utility','residents'):
            self.click('tab:'+tab)
            self.app.render()
        self.click('tab:history')
        self.click('scope')
        self.click('kind')
        self.assertEqual(self.app.log_scope,'all')
        self.assertEqual(self.app.log_kind,'gather')
        self.app.handle(pygame.event.Event(pygame.VIDEORESIZE,w=1100,h=760))
        self.app.command('tab:status')
        self.app.scroll = 20
        self.app.render()
        self.assertEqual(self.app.screen.get_size(),(1100,760))
        self.app.command('pause')
        tick = self.world.tick
        self.app.update(10)
        self.assertEqual(self.world.tick,tick)

    def test_frame_budget_preserves_pending_ticks_and_eventual_state(self):
        self.app.speed = 20
        self.app.update(1,time_budget=0)
        self.assertEqual(self.world.tick,1)
        self.assertAlmostEqual(self.app.accumulator,19.75)
        while self.app.accumulator >= .25:
            self.app.update(0)
        expected = World(42,32)
        Simulation(expected).step(80)
        self.assertEqual(json.dumps(expected.state(),sort_keys=True),json.dumps(self.world.state(),sort_keys=True))
