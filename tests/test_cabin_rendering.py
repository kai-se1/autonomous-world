import json,os,tempfile,unittest
from copy import deepcopy
from pathlib import Path
os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy'
import pygame
from autonomous_world.model import World
from autonomous_world.cabin import enable_cabin
from autonomous_world.cabin_view import room,ROOF_ALPHA
from autonomous_world.scene_projection import CabinLens
from autonomous_world.simulation import Simulation
from autonomous_world.ui import ObserverApp
from autonomous_world.building_art import structure
from autonomous_world.construction import BUILDING_SPECS

class CabinRenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=enable_cabin(World());Simulation(cls.scene).step(500)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.w=deepcopy(self.scene)
        self.app=ObserverApp(self.w,settings_path=Path(self.temp.name)/'display.json')
        self.app.alpha=1.;self.app.render()

    def tearDown(self):self.app.close();self.temp.cleanup()

    def test_continuous_map_shows_every_resident_and_keeps_simulation_unchanged(self):
        before=json.dumps(self.w.state(),sort_keys=True)
        self.assertEqual(len(self.app.renderer.hitboxes),10)
        self.assertFalse(self.app.room_view)
        self.assertIsNotNone(self.app.camera.lens)
        self.app.command('hearth');self.app.render();self.app.command('hearth');self.app.render()
        self.assertFalse(self.app.room_view)
        self.assertEqual(before,json.dumps(self.w.state(),sort_keys=True))

    def test_roof_is_faint_and_floor_fixtures_and_people_are_opaque(self):
        self.assertLessEqual(ROOF_ALPHA,20)
        for pixel in ((30,40),(200,190),(250,70),(450,390)):
            self.assertEqual(room(0,True).get_at(pixel).a,255)
        for kind,spec in BUILDING_SPECS.items():
            image=structure(kind,4)
            self.assertEqual(image.get_at((6+spec['size'][0]*16,28+spec['size'][1]*16)).a,255)
        self.assertFalse(any('roof' in key for key in self.app.settings))

    def test_selection_zoom_and_camera_never_change_cutaway_or_thermal_state(self):
        before=json.dumps(self.w.state(),sort_keys=True)
        for z in (16,32,44,64):
            self.app.camera.zoom=z
            for i in (0,9):
                self.app.select(i);self.app.render()
                self.assertIsNotNone(self.app.camera.lens)
                self.assertFalse(self.app.room_view)
        self.app.camera.pan(130,-60);self.app.render()
        self.assertEqual(before,json.dumps(self.w.state(),sort_keys=True))

    def test_dense_labels_and_bubbles_do_not_hide_people(self):
        self.app.observer.update_bubbles(self.w,1,1)
        self.app.render()
        self.assertLessEqual(len(self.app.last_names),1)
        self.assertLessEqual(len(self.app.last_bubbles),1)
        labels=list(self.app.last_names.values())+[v[1] for v in self.app.last_bubbles]
        self.assertTrue(all(not label.colliderect(body) for label in labels for body in self.app.renderer.hitboxes.values()))

    def test_projection_mouse_inverse_pan_and_zoom_are_consistent(self):
        camera=self.app.camera
        for x,y in ((0,0),(67,64),(69,65),(72,67),(127,127),(69,80)):
            px=camera.project((x,y));actual=camera.unproject(px)
            self.assertAlmostEqual(actual[0],x,places=6);self.assertAlmostEqual(actual[1],y,places=6)
        anchor=(330,200);before=camera.unproject(anchor)
        camera.set_zoom(48,anchor);after=camera.unproject(anchor)
        self.assertAlmostEqual(before[0],after[0],places=5);self.assertAlmostEqual(before[1],after[1],places=5)

    def test_audio_controls_pause_and_save_load_use_one_director(self):
        app=self.app;audio=app.audio;before=json.dumps(self.w.state(),sort_keys=True)
        app.command('audio');app.render();self.assertIn('sound:music:mute',app.controls)
        app.command('sound:music:mute');self.assertTrue(audio.prefs['muted']['music'])
        app.paused=True;app.update(10);self.assertEqual(before,json.dumps(self.w.state(),sort_keys=True))
        app.savefile=Path(self.temp.name)/'world.json';app.command('save');app.command('load');app.render()
        self.assertIs(app.audio,audio)
        self.assertIsNotNone(app.world.cabin)
