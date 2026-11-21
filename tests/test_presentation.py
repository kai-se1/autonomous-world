import json
import tempfile
import unittest
from pathlib import Path
from autonomous_world.model import World
from autonomous_world.simulation import Simulation
from autonomous_world.presentation import (appearance, name, activity, expression, explain,
                                          filtered_events, recorded_choice, format_event)
from autonomous_world.viewstate import Observer, Camera, load_settings, save_settings, DEFAULTS


class PresentationTests(unittest.TestCase):
    def setUp(self):
        self.world = World(42,16,2)
        self.agent = self.world.agents[0]

    def test_ten_distinct_looks_and_scalable_ids(self):
        self.assertEqual(len(set(appearance(i) for i in range(10))),10)
        self.assertEqual(len(set(name(i) for i in range(100))),100)
        self.assertEqual(appearance(100),appearance(0))

    def test_activity_follows_execution_stage(self):
        a = self.agent
        a.action = dict(kind='gather',path=[(0,0)],resource='wood')
        self.assertEqual(activity(a),'move')
        a.action['path'].clear()
        self.assertEqual(activity(a),'gather')
        a.action = None
        self.assertEqual(activity(a),'idle')

    def test_expression_is_read_only_and_greeting_smiles(self):
        a = self.agent
        a.needs['hunger'] = 90
        before = json.dumps(self.world.state())
        self.assertEqual(expression(a,'idle'),'hungry')
        self.assertEqual(expression(a,'greet'),'happy')
        self.assertEqual(before,json.dumps(self.world.state()))
        a.needs['hunger'] = 10
        a.needs['fatigue'] = 90
        self.assertEqual(expression(a,'idle'),'sleepy')
        a.needs['hunger'] = 90
        a.needs['fatigue'] = 10.
        self.assertEqual(before,json.dumps(self.world.state()))

    def test_reason_uses_frozen_evidence_not_current_hunger(self):
        c = dict(kind='eat',parts=dict(N=.8,G=0,P=.2,C=.1,D=0))
        self.agent.needs['hunger'] = 0
        self.assertIn('お腹が空いて',explain(self.agent,c))
        c['parts']['N'] = .1
        self.agent.needs['hunger'] = 100
        self.assertNotIn('お腹が空いて',explain(self.agent,c))
        c = dict(kind='gather',resource='food',parts=dict(N=.8,G=1,P=.2,C=.1,D=0))
        snapshot = dict(inventory=dict(food=1),needs=self.agent.needs.copy())
        self.assertIn('補充',explain(self.agent,c,snapshot))
        self.assertNotIn('補充',explain(self.agent,c))
        for kind in ('rest','gather','greet','explore','eat'):
            c['kind'] = kind
            for word in ('建築','家を','交換','農場','共同作業'):
                self.assertNotIn(word,explain(self.agent,c,snapshot))

    def test_rest_reason_and_goal_personality_evidence(self):
        needs = dict(hunger=10,fatigue=90,health=99,comfort=80)
        c = dict(kind='rest',parts=dict(N=.9,G=0,P=.9,C=.1,D=.02))
        reason = explain(self.agent,c,dict(needs=needs))
        self.assertIn('疲れ',reason)
        self.assertIn('性格',reason)
        self.assertNotIn('長期目標',reason)
        c['parts']['G'] = 1
        self.assertIn('長期目標',explain(self.agent,c,dict(needs=needs)))

    def test_legacy_rounded_scores_never_invent_resource(self):
        event = dict(tick=3,agent=0,kind='decision',message='gather S=0.700 N=0.8',scores=[
            dict(kind='gather',score=.7,resource='food'),dict(kind='gather',score=.9,resource='wood')])
        self.assertEqual(recorded_choice(event)['resource'],'food')
        self.assertIn('食料',format_event(event))
        event['scores'][1]['score'] = .70001
        self.assertNotIn('resource',recorded_choice(event))
        self.assertIn('資源',format_event(event))

    def test_filtered_logs_newest_first_without_changing_data(self):
        Simulation(self.world).step(30)
        before = json.dumps(self.world.state())
        events = filtered_events(self.world,0,'gather')
        self.assertTrue(events)
        self.assertTrue(all(e['agent']==0 for e in events))
        self.assertEqual([e['tick'] for e in events],sorted([e['tick'] for e in events],reverse=True))
        for e in events:
            self.assertIn('ハル',format_event(e))
        self.assertEqual(before,json.dumps(self.world.state()))

    def test_smooth_interpolation_does_not_change_simulation(self):
        a = self.agent
        observer = Observer(self.world)
        a.pos = (1,1)
        observer.before_step(self.world)
        a.pos = (2,1)
        observer.after_step(self.world)
        before = json.dumps(self.world.state())
        self.assertEqual(observer.position(a,.5),(2.,1.78))
        self.assertEqual(observer.visible_activity(a,.5),'move')
        self.assertEqual(observer.directions[a.id],'right')
        self.assertEqual(before,json.dumps(self.world.state()))

    def test_speech_matches_stage_expires_and_deduplicates(self):
        a = self.agent
        observer = Observer(self.world)
        a.action = dict(kind='eat')
        observer.update_bubbles(self.world,1)
        self.assertEqual(observer.bubbles[0]['text'],'いただきます！')
        observer.update_bubbles(self.world,4)
        self.assertNotIn(0,observer.bubbles)
        a.action = dict(kind='rest')
        observer.update_bubbles(self.world,8)
        self.assertIn('休もう',observer.bubbles[0]['text'])
        a.action = dict(kind='eat')
        observer.update_bubbles(self.world,9)
        self.assertNotIn(0,observer.bubbles)
        observer.update_bubbles(self.world,16)
        self.assertNotIn(0,observer.bubbles)  # Not continuously reissued.

    def test_camera_zoom_anchor_follow_and_edge_stability(self):
        c = Camera(128,960,782)
        anchor = (250,400)
        before = c.unproject(anchor)
        c.set_zoom(40,anchor)
        for a,b in zip(before,c.unproject(anchor)):
            self.assertAlmostEqual(a,b)
        c.x,c.y = 64,64
        c.follow((80,80),.1)
        self.assertTrue(64<c.x<80)
        for _ in range(100):
            c.follow((0,0),.1)
        old = c.x,c.y
        for _ in range(50):
            c.follow((0,0),.1)
        self.assertEqual(old,(c.x,c.y))
        self.assertEqual(c.x,c.width/c.zoom/2)

    def test_settings_separate_and_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'settings.json'
            self.assertEqual(load_settings(path),DEFAULTS)
            settings = dict(DEFAULTS,icons=False,zoom=40)
            save_settings(path,settings)
            self.assertEqual(load_settings(path),settings)
            path.write_text('{"zoom":999,"names":"false"}',encoding='utf8')
            self.assertEqual(load_settings(path)['zoom'],48)
            self.assertTrue(load_settings(path)['names'])
            path.write_text('[]',encoding='utf8')
            self.assertEqual(load_settings(path),DEFAULTS)
            path.write_text('{"zoom":true}',encoding='utf8')
            self.assertEqual(load_settings(path)['zoom'],32)
