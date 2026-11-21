import json,os,tempfile,unittest,wave
from pathlib import Path
os.environ['SDL_AUDIODRIVER']='dummy'
import pygame
from autonomous_world.audio import AudioDirector,MusicSchedule,preferences,ASSETS

class AudioTests(unittest.TestCase):
    def test_period_changes_wait_for_track_and_gap(self):
        s=MusicSchedule()
        self.assertIsNone(s.due(1,'morning'))
        self.assertEqual(s.due(2,'morning'),'morning');s.start(2,'morning',40)
        self.assertIsNone(s.due(30,'night'))
        self.assertIsNone(s.due(42,'night'))
        self.assertEqual(s.due(100,'day'),'day')

    def test_disabled_music_does_not_start(self):
        self.assertIsNone(MusicSchedule().due(100,'night',False))

    def test_preferences_migrate_clamp_and_persist(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/'old.json';new=Path(d)/'audio.json'
            old.write_text(json.dumps({'audio':{'bgm':.2,'ambient':2,'sfx':-.5}}))
            p=preferences(new,old)
            self.assertEqual((p['music'],p['environment'],p['effects']),(.2,1,0))
            a=AudioDirector(new,old);a.adjust('music','mute');a.close()
            self.assertTrue(preferences(new)['muted']['music'])

    def test_missing_recording_is_cached_without_raising(self):
        with tempfile.TemporaryDirectory() as d:
            a=AudioDirector(Path(d)/'settings.json',assets=Path(d))
            self.assertIsNone(a.sound('absent'));self.assertIsNone(a.sound('absent'))
            self.assertEqual(len(a.errors),1);a.close()

    def test_loop_stops_after_source_disappears_and_mute_is_immediate(self):
        with tempfile.TemporaryDirectory() as d:
            a=AudioDirector(Path(d)/'settings.json')
            a.loop('fire',1,1,0,2)
            self.assertTrue(a.channels[1].get_busy())
            a.adjust('environment','mute');self.assertEqual(a.level('environment'),0)
            a.adjust('environment','mute');a.loop('fire',1,0,0,10)
            self.assertFalse(a.channels[1].get_busy());a.close()

    def test_effect_cooldown_and_voice_limit(self):
        with tempfile.TemporaryDirectory() as d:
            a=AudioDirector(Path(d)/'settings.json')
            for _ in range(20):a.effect('dish',cooldown=1)
            self.assertEqual(len(a.played),1)
            for i in range(20):a.effect('dish',group=str(i))
            self.assertLessEqual(sum(c.get_busy() for c in a.channels[7:11]),4);a.close()

    def test_real_pcm_tracks_and_ambient_files_are_present(self):
        for key in ('morning','day','evening','night'):
            with wave.open(str(ASSETS/('bgm-'+key+'.wav'))) as f:
                self.assertGreater(f.getnframes()/f.getframerate(),30)
                self.assertEqual(f.getsampwidth(),2)
        for key in ('fire','simmer','purr','wind','step-snow-1'):
            self.assertGreater((ASSETS/(key+'.wav')).stat().st_size,1000)

if __name__=='__main__':unittest.main()
