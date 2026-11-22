import os,json,tempfile,unittest
from copy import deepcopy
from pathlib import Path
os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy'
from autonomous_world.sideworld import SideWorld,FORMAT
class SideWorldTests(unittest.TestCase):
    def test_surface_routes_cross_ramps_and_bridge_without_jumps(self):
        w=SideWorld()
        for x in range(191):
            self.assertLessEqual(abs(w.surface(x+1)-w.surface(x)),1)
            self.assertAlmostEqual(w.surface(x+.5),(w.surface(x)+w.surface(x+1))/2)
        self.assertEqual(len(w.route_outside(0,191)),191)
        self.assertGreater(w.ground(98),w.surface(98))
    def test_twenty_thousand_ticks_all_life_and_reservations(self):
        w=SideWorld();phases={0:set(),1:set()};maxwait=0;previous_width=8
        for tick in range(20000):
            w.step()
            indoor=[a for a in w.agents if w.inside(a)]
            self.assertEqual(len({tuple(a.place['cell']) for a in indoor}),len(indoor))
            for a in w.agents:
                phases[a.id].add((a.action or {}).get('kind'))
                self.assertTrue(all(0<=v<=100 for v in a.needs.values()))
                self.assertTrue(all(v>=0 for v in a.inventory.values()))
                self.assertLessEqual(a.wait,12);maxwait=max(maxwait,a.wait)
                if w.inside(a):
                    x,y=a.place['cell'];self.assertTrue(0<=x<w.house['width'] and 1<=y<=6)
                    self.assertNotIn((x,y),w.blocked())
                else:self.assertTrue(0<=a.place['x']<192)
            self.assertTrue(all(0<=r['amount']<=r['capacity'] for r in w.resources))
            self.assertTrue(all(v>=0 for v in w.stock.values()));self.assertGreaterEqual(w.servings,0)
            self.assertGreaterEqual(w.house['width'],previous_width);previous_width=w.house['width']
        for seen in phases.values():
            self.assertTrue({'gather','home','rest','sleep','eat','exit'}<=seen)
        self.assertEqual(w.metrics['built'],1);self.assertEqual(w.metrics['crafted'],1)
        self.assertGreater(w.metrics['batches'],3);self.assertGreater(w.metrics['entries'],2)
        self.assertTrue(w.project['paid']);self.assertTrue(w.furniture['paid'])
        self.assertEqual(w.house['width'],10)
    def test_multiple_seeds_have_food_and_build(self):
        for seed in (1,7,17,99):
            w=SideWorld(seed);w.step(12000)
            self.assertGreater(w.metrics['meals'],2)
            self.assertEqual(w.metrics['built'],1)
            self.assertTrue(all(a.wait<=12 for a in w.agents))
    def test_fixed_step_batches_and_save_restore_are_identical(self):
        a=SideWorld(7);b=SideWorld(7)
        for _ in range(100):a.step(20)
        b.step(2000);self.assertEqual(a.state(),b.state())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'new.json';a.save(p);b=SideWorld.load(p)
            a.step(1500);b.step(1500);self.assertEqual(a.state(),b.state())
    def test_old_save_is_rejected_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'old.json';old='{"version":4,"tick":35}';p.write_text(old)
            with self.assertRaises(ValueError):SideWorld().save(p)
            with self.assertRaises(ValueError):SideWorld.load(p)
            self.assertEqual(p.read_text(),old)
    def test_every_furniture_has_reachable_distinct_use_cell(self):
        w=SideWorld()
        for key,cell in w.cells().items():
            self.assertIsNotNone(w.route_room(w.cells()['door'],cell))
        self.assertNotEqual(w.cells()['bed0'],w.cells()['bed1'])
        self.assertNotEqual(w.cells()['chair0'],w.cells()['chair1'])
    def test_paid_build_materials_are_not_consumed_twice(self):
        w=SideWorld();w.stock.update(wood=8,stone=4)
        for a in w.agents:
            a.place=dict(zone='outside',x=76.);w.action(a,'build','test',target=76,work=0)
        for _ in range(80):w.step()
        self.assertEqual(w.metrics['built'],1);self.assertEqual(w.stock['stone'],0)
        self.assertTrue(w.project['paid'])
        self.assertEqual(w.project['progress'],120)
    def test_kitchen_reserves_food_once_across_save(self):
        w=SideWorld();a=w.agents[0];a.place=dict(zone='cabin',cell=[6,2])
        w.room_job(a,'cook','cook','test');w.kitchen['chef']=0;w.stock['food']=2
        w.indoor(a);self.assertEqual(w.stock['food'],0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'new.json';w.save(p);b=SideWorld.load(p)
            for _ in range(31):w.indoor(a);b.indoor(b.agents[0])
            self.assertEqual(w.state(),b.state());self.assertEqual(w.servings,2)
            self.assertEqual(w.metrics['batches'],1)
class SideViewTests(unittest.TestCase):
    def setUp(self):
        from autonomous_world.sideview import SideApp
        self.temp=tempfile.TemporaryDirectory();self.app=SideApp(savefile=Path(self.temp.name)/'new.json',audio=False)
        self.app.render()
    def tearDown(self):self.app.close();self.temp.cleanup()
    def test_cached_text_and_scaled_canvas_follow_changes(self):
        import pygame
        a=self.app
        a.canvas.fill((0,0,0))
        a.text('cache test',10,10,11,(255,255,255))
        expected=a.fonts[11].render('cache test',False,(255,255,255))
        self.assertEqual(pygame.image.tostring(a.canvas.subsurface((10,10,*expected.get_size())),'RGB'),
                         pygame.image.tostring(expected,'RGB'))
        cached=a.text_cache[('cache test',11,(255,255,255))]
        a.text('cache test',10,10,11,(255,255,255))
        self.assertIs(cached,a.text_cache[('cache test',11,(255,255,255))])
        a.text('cache test',10,10,11,(200,100,50))
        self.assertIn(('cache test',11,(200,100,50)),a.text_cache)
        a.render()
        scaled=a.scaled_canvas
        a.render()
        self.assertIs(scaled,a.scaled_canvas)
        a.screen=pygame.display.set_mode((1920,1200),pygame.RESIZABLE)
        a.render()
        self.assertEqual(a.scaled_canvas.get_size(),(1920,1200))
        self.assertEqual(pygame.image.tostring(a.scaled_canvas,'RGB'),
                         pygame.image.tostring(pygame.transform.scale(a.canvas,(1920,1200)),'RGB'))
    def test_click_house_escape_and_camera_restore_preserve_world(self):
        import pygame
        a=self.app;a.scene.x=78.5;a.scene.zoom=1.4;a.render()
        camera=(a.scene.x,a.scene.y,a.scene.zoom);before=deepcopy(a.world.state())
        box=a.scene.house_hit;point=(int(box.centerx*a.factor),int(box.centery*a.factor))
        a.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=point))
        self.assertTrue(a.scene.room);a.render();self.assertEqual(a.world.state(),before)
        a.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
        self.assertFalse(a.scene.room);self.assertEqual(camera,(a.scene.x,a.scene.y,a.scene.zoom))
        self.assertEqual(a.world.state(),before)
    def test_unobserved_world_advances_and_saves_from_inside(self):
        a=self.app;a.command('house');a.update(2.);self.assertEqual(a.world.tick,8)
        a.command('save');before=deepcopy(a.world.state());a.world.step(100)
        a.command('load');self.assertEqual(before,a.world.state());self.assertTrue(a.scene.room)
        a.command('outside');self.assertEqual(before,a.world.state())
    def test_follow_asks_instead_of_switching_automatically(self):
        a=self.app;a.follow=True;a.world.enter(a.world.agents[0]);a.update(.01)
        self.assertTrue(a.follow_question);self.assertFalse(a.scene.room)
        a.command('yes-follow');self.assertTrue(a.scene.room)
        a.command('outside');self.assertFalse(a.follow)
    def test_pause_and_collapsible_panels_and_clicks(self):
        a=self.app;self.assertFalse(a.panel);a.command('panel');a.render();self.assertTrue(a.panel)
        a.command('history');a.render();self.assertTrue(a.history_panel)
        a.command('pause');tick=a.world.tick;a.update(10);self.assertEqual(tick,a.world.tick)
    def test_rendering_has_one_identity_per_resident_and_is_readonly(self):
        a=self.app;a.world.enter(a.world.agents[0]);before=deepcopy(a.world.state())
        a.render();self.assertNotIn(0,a.scene.hits)
        a.command('house');a.render();self.assertIn(0,a.scene.hits);self.assertNotIn(1,a.scene.hits)
        self.assertEqual(before,a.world.state())

class SideAudioIntegrationTests(unittest.TestCase):
    def setUp(self):
        from autonomous_world.sideview import SideApp,SideAudio
        self.temp=tempfile.TemporaryDirectory();self.app=SideApp(savefile=Path(self.temp.name)/'new.json',audio=False)
        self.app.audio=SideAudio(Path(self.temp.name)/'audio.json');self.app.render()
    def tearDown(self):self.app.close();self.temp.cleanup()
    def test_world_music_never_restarts_on_entry_exit_or_reload(self):
        a=self.app;a.paused=True;a.update(3);manager=a.audio.manager
        before=(manager.schedule.current,manager.schedule.count,manager.schedule.ends)
        a.command('house');a.update(.1);a.command('outside');a.update(.1)
        a.command('save');a.world.tick=700;a.command('load');a.update(.1)
        self.assertEqual(before,(manager.schedule.current,manager.schedule.count,manager.schedule.ends))
        self.assertIs(a.audio.manager,manager)
    def test_paused_audio_has_no_new_action_effects(self):
        a=self.app;a.update(.1);a.paused=True;played=list(a.audio.manager.played)
        for _ in range(10):a.world.agents[0].place['x']+=1;a.update(.1)
        self.assertEqual(played,a.audio.manager.played)
    def test_view_switch_does_not_duplicate_actors_or_items_or_clock(self):
        a=self.app;a.world.step(1600);state=deepcopy(a.world.state())
        for _ in range(10):a.command('house');a.render();a.command('outside');a.render()
        self.assertEqual(state,a.world.state())
    def test_headless_entry_does_not_import_pygame(self):
        import subprocess,sys
        from pathlib import Path
        root=Path(__file__).resolve().parents[1].as_posix()
        code=('import sys; sys.path.insert(0, "'+root+'"); '
              'import autonomous_world.sideview; assert "pygame" not in sys.modules')
        result=subprocess.run([sys.executable,'-c',code],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)

class SideAtomicTests(unittest.TestCase):
    def test_two_collectors_cannot_take_same_last_resource(self):
        w=SideWorld();index=next(i for i,r in enumerate(w.resources) if r['kind']=='wood')
        r=w.resources[index];r['amount']=1
        for a in w.agents:
            a.place=dict(zone='outside',x=float(r['x']))
            w.action(a,'gather','test',target=r['x'],resource=index,work=11)
        w.step()
        self.assertEqual(sum(a.inventory['wood'] for a in w.agents),1)
        self.assertEqual(r['amount'],0)
    def test_build_resume_keeps_paid_materials_and_progress(self):
        w=SideWorld();w.stock.update(wood=8,stone=4);a=w.agents[0]
        a.place=dict(zone='outside',x=76.);w.action(a,'build','test',target=76,work=0)
        for _ in range(20):w.outdoor(a)
        self.assertEqual(w.project['progress'],20);self.assertEqual(w.stock['stone'],0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'new.json';w.save(p);b=SideWorld.load(p)
            for _ in range(100):w.outdoor(a);b.outdoor(b.agents[0])
            self.assertEqual(w.state(),b.state());self.assertTrue(w.project['complete'])
            self.assertEqual(w.metrics['built'],1)

if __name__=='__main__':unittest.main()
