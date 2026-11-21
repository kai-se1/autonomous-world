import json
import os
import tempfile
import unittest
from pathlib import Path
os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
import pygame
from autonomous_world.construction import new_world
from autonomous_world.hearth import enable_hearth
from autonomous_world.hearth_view import pet_art,sleeper,room_art
from autonomous_world.simulation import Simulation
from autonomous_world.ui import ObserverApp
from autonomous_world.persistence import save
from autonomous_world.model import World


class HearthRenderingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.world=enable_hearth(new_world())
        Simulation(self.world).step(500)
        self.app=ObserverApp(self.world,self.root/'save.json',self.root/'display.json')

    def tearDown(self):
        self.app.close();self.tmp.cleanup()

    def test_automatic_room_click_selection_overlays_and_readonly_render(self):
        app=self.app
        before=json.dumps(self.world.state(),sort_keys=True)
        app.update(0);app.render()
        self.assertTrue(app.room_view)
        self.assertEqual(len(app.renderer.hitboxes),10)
        self.assertEqual(len(app.last_icons),10)
        self.assertTrue(all(not a.colliderect(b) for i,a in app.renderer.hitboxes.items() for j,b in app.renderer.hitboxes.items() if i!=j))
        point=app.renderer.hitboxes[3].center
        app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=point))
        self.assertEqual(app.selected,3)
        for tab in ('status','history','utility','residents','buildings'):
            app.tab=tab;app.render()
        self.assertEqual(before,json.dumps(self.world.state(),sort_keys=True))
        app.command('hearth');app.render();self.assertFalse(app.room_view)
        self.assertEqual(len(app.renderer.hitboxes),0)
        app.command('hearth');app.render();self.assertTrue(app.room_view)
        app.command('hearth')
        app.command('project:'+self.world.hearth.house)
        self.assertTrue(app.room_view)

    def test_room_pause_and_animation_use_only_presentation_time(self):
        app=self.app;app.room_view=True;app.paused=True
        before=json.dumps(self.world.state(),sort_keys=True)
        for key in ('icons','bubbles','names','fps'):app.settings[key]=False
        app.render();pixels=pygame.image.tostring(app.screen,'RGB')
        app.update(1);app.render()
        self.assertEqual(pixels,pygame.image.tostring(app.screen,'RGB'))
        self.assertEqual(before,json.dumps(self.world.state(),sort_keys=True))
        app.animation_time=.6;app.render()
        self.assertNotEqual(pixels,pygame.image.tostring(app.screen,'RGB'))
        self.assertEqual(before,json.dumps(self.world.state(),sort_keys=True))

    def test_old_save_load_keeps_feature_and_returns_to_outdoors(self):
        for world in (World(7,32),new_world(7,32)):
            save(world,self.root/'save.json')
            self.app.room_view=True
            self.app.file_action('load');self.app.render()
            self.assertIsNotNone(self.app.world.hearth)
            self.assertIsNone(self.app.world.hearth.house)
            self.assertFalse(self.app.room_view)
            self.assertEqual(self.app.world.seed,7)

    def test_original_pet_and_sleep_frames_are_distinct_cached_sprites(self):
        self.assertIs(room_art(0),room_art(0))
        self.assertNotEqual(pygame.image.tostring(room_art(0),'RGBA'),pygame.image.tostring(room_art(1),'RGBA'))
        sprites=[pet_art('dog','curl'),pet_art('cat','lap',variant=1),pet_art('cat','curl',variant=2)]
        self.assertEqual(len({pygame.image.tostring(s,'RGBA') for s in sprites}),3)
        self.assertEqual(len({pygame.image.tostring(sleeper(i,0),'RGBA') for i in range(10)}),10)


if __name__=='__main__':unittest.main()
