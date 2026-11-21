"""Audio contract checks with recorded assets and deterministic virtual channels."""
import json,os,tempfile,unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
os.environ['SDL_AUDIODRIVER']='dummy'
import pygame
from autonomous_world.audio import AudioDirector,preferences,DEFAULTS
from autonomous_world.model import World
from autonomous_world.cabin import enable_cabin
from autonomous_world.simulation import Simulation
from autonomous_world.viewstate import Camera
from autonomous_world.scene_projection import CabinLens
from autonomous_world.persistence import save,load

class Channel:
    def __init__(self):self.busy=False;self.starts=[];self.volume=None
    def get_busy(self):return self.busy
    def play(self,source,**kwargs):self.busy=True;self.starts.append((source,kwargs))
    def set_volume(self,*volume):self.volume=volume
    def stop(self):self.busy=False

class AudioIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=enable_cabin(World());Simulation(cls.scene).step(500)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)
        self.w=deepcopy(self.scene)
        self.audio=AudioDirector(self.path/'audio.json')
        self.assertTrue(self.audio.enabled)
        self.audio.channels=[Channel() for _ in range(12)]
        c=Camera(128,960,782,44);c.lens=CabinLens(self.w.cabin.main(self.w))
        c.x,c.y=c.lens.cx,c.lens.cy
        self.app=SimpleNamespace(world=self.w,camera=c,viewport=pygame.Rect(0,86,960,782),paused=False,selected=0)

    def tearDown(self):self.audio.close();self.temp.cleanup()

    def update(self,dt=1):self.audio.update(self.app,dt)

    def test_music_survives_time_camera_selection_and_load_until_real_end(self):
        self.update(3);a=self.audio;track=a.schedule.current;ends=a.schedule.ends
        self.assertEqual(track,'evening')
        for tick in (0,700,1600,2300):
            self.w.tick=tick;self.app.selected+=1;self.app.camera.x+=1;self.update(.2)
            self.assertEqual(a.schedule.current,track)
        save(self.w,self.path/'world.json');self.app.world=load(self.path/'world.json');self.update(.2)
        self.assertEqual(len(a.channels[0].starts),1);self.assertEqual(a.schedule.ends,ends)
        a.channels[0].stop();self.update(ends-a.now+.01)
        self.assertIsNone(a.schedule.current)
        self.app.world.tick=1500 # morning, skip all past periods
        self.update(a.schedule.next_at-a.now+.01)
        self.assertEqual(a.schedule.current,'morning')
        self.assertEqual(len(a.channels[0].starts),2)
        self.assertEqual(a.channels[0].starts[0][1]['fade_ms'],2500)

    def test_pause_never_emits_new_action_sounds(self):
        self.update();self.app.paused=True
        for i in range(60):
            self.w.hearth.record(self.w.agents[0])['pos'][0]+= .01
            self.update(.1)
        self.assertEqual(self.audio.played,[])

    def test_20x_has_real_time_cooldowns_and_does_not_mutate_simulation(self):
        for speed in (1,5,20):
            for frame in range(60):
                Simulation(self.w).step(speed)
                before=json.dumps(self.w.state(),sort_keys=True) if frame==59 else None
                self.update(1/30)
                if before:self.assertEqual(before,json.dumps(self.w.state(),sort_keys=True))
                for c in self.audio.channels[7:11]:c.stop()
        stamps=[t for t,key in self.audio.played if key.startswith('step-')]
        self.assertTrue(all(b-a>=.65-1e-8 for a,b in zip(stamps,stamps[1:])))

    def test_fire_and_cooking_end_or_removal_stop_loops(self):
        a=self.audio;self.w.cabin.fire['lit']=True
        chef=self.w.agents[0];self.w.hearth.record(chef)['phase']='cook'
        self.w.cabin.kitchen.update(chef=chef.id,batch={'progress':10})
        self.update(3)
        self.assertTrue(a.channels[1].get_busy());self.assertTrue(a.channels[2].get_busy())
        self.w.cabin.fire['lit']=False;self.w.cabin.kitchen['batch']=None;self.update(10)
        self.assertFalse(a.channels[1].get_busy());self.assertFalse(a.channels[2].get_busy())
        self.w.cabin.fire['lit']=True;self.update(3)
        self.w.cabin.main(self.w)['status']='paused';self.update(10)
        self.assertFalse(a.channels[1].get_busy())

    def test_selection_has_no_volume_role_zoom_and_offscreen_reduce_life(self):
        self.update(2);a=self.audio;pos=(8,5)
        near=a.spatial(self.app,pos,True)
        self.app.selected=9;self.assertEqual(near,a.spatial(self.app,pos,True))
        self.app.camera.zoom=20;self.assertLess(a.spatial(self.app,pos,True)[0],near[0])
        self.app.camera.x=110;self.app.camera.y=110
        self.assertEqual(a.spatial(self.app,pos,True)[0],0)
        self.update(10);self.assertFalse(a.channels[1].get_busy())
        self.app.camera.overview=True;self.update(10)
        self.assertTrue(all(not c.get_busy() for c in a.channels[1:7]))

    def test_rain_only_when_weather_says_rain(self):
        self.update(3);self.assertFalse(self.audio.channels[6].get_busy())
        self.w.cabin.weather['kind']='rain';self.update(3)
        self.assertTrue(self.audio.channels[6].get_busy())
        self.w.cabin.weather['kind']='clear';self.update(10)
        self.assertFalse(self.audio.channels[6].get_busy())

    def test_bad_nested_settings_and_missing_device_are_nonfatal(self):
        p=self.path/'bad.json';p.write_text('{"audio": []}')
        self.assertEqual(preferences(p)['music'],DEFAULTS['music'])
        with patch('pygame.mixer.get_init',return_value=None),patch('pygame.mixer.init',side_effect=pygame.error('unavailable')):
            a=AudioDirector(p);self.assertFalse(a.enabled);a.update(self.app,1);a.close()

    def test_muting_writes_settings_and_silences_active_groups(self):
        self.update(3);a=self.audio
        a.effect('dish');self.assertTrue(a.channels[7].get_busy())
        a.adjust('effects','mute');self.assertFalse(a.channels[7].get_busy())
        a.adjust('environment','mute');self.assertEqual(a.channels[1].volume,(0.,0.))
        a.adjust('music','mute');self.assertEqual(a.channels[0].volume,(0.,))
        prefs=preferences(self.path/'audio.json');self.assertTrue(all(prefs['muted'].values()))

if __name__=='__main__':unittest.main()
