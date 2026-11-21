import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from autonomous_world.model import World
from autonomous_world.construction import new_world
from autonomous_world.hearth import enable_hearth,SEATS,BEDS,room_path
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save,load
from autonomous_world.ai import candidates
from autonomous_world.actions import fail
from autonomous_world.presentation import explain


def canonical(world):
    return json.dumps(world.state(),sort_keys=True)


class HearthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evening=enable_hearth(new_world())
        Simulation(cls.evening).step(500)

    def test_old_save_migration_preserves_map_agents_rng_and_projects(self):
        for w in (World(11,32),new_world(11,32)):
            before=deepcopy(w.state())
            rng=w.rng.getstate()
            enable_hearth(w)
            after=w.state()
            for key in ('agents','tiles','resources','tick','rng','events'):
                self.assertEqual(before[key],after[key])
            if 'village' in before:self.assertEqual(before['village'],after['village'])
            self.assertEqual(rng,w.rng.getstate())
            self.assertEqual(after['version'],3)
            Simulation(w).step(1)
            self.assertIsNone(w.hearth.house)

    def test_ten_residents_gather_in_neighboring_distinct_seats(self):
        w=deepcopy(self.evening)
        people=[w.hearth.record(a) for a in w.agents]
        self.assertEqual(sum(r['inside'] for r in people),10)
        self.assertEqual(len({r['seat'] for r in people}),10)
        self.assertEqual(set(tuple(r['pos']) for r in people),set(SEATS))
        self.assertTrue(all(r['phase'] in ('snug','doze') for r in people))
        self.assertTrue(any(abs(x-u)+abs(y-v)==1 for x,y in SEATS for u,v in SEATS))

    def test_commitment_keeps_positions_and_outdoor_goals(self):
        w=enable_hearth(new_world());Simulation(w).step(350)
        people=[a for a in w.agents if w.hearth.inside(a) and w.hearth.record(a)['phase']=='snug']
        self.assertGreaterEqual(len(people),7)
        before={a.id:(w.hearth.record(a)['pos'][:],w.hearth.record(a)['entered'],a.goal) for a in people}
        Simulation(w).step(200)
        for a in people:
            r=w.hearth.record(a)
            self.assertTrue(r['inside'])
            self.assertEqual((r['pos'],r['entered'],a.goal),before[a.id])
        self.assertEqual(len(w.hearth.available(w.agents[0])),1)

    def test_night_shared_beds_and_pets_are_actually_settled(self):
        w=deepcopy(self.evening);Simulation(w).step(400)
        self.assertTrue(all(w.hearth.record(a)['phase']=='sleep' for a in w.agents))
        self.assertEqual({tuple(w.hearth.record(a)['pos']) for a in w.agents},set(BEDS))
        self.assertTrue(all(p['pose']=='curl' and p['host'] is not None for p in w.hearth.pets))
        self.assertEqual(len({tuple(p['pos']) for p in w.hearth.pets}),3)
        self.assertTrue(all(sum((a['pos'][i]-b['pos'][i])**2 for i in (0,1))>.36
                            for a in w.hearth.pets for b in w.hearth.pets if a['id']!=b['id']))
        positions=[w.hearth.record(a)['pos'][:] for a in w.agents]
        Simulation(w).step(100)
        self.assertEqual(positions,[w.hearth.record(a)['pos'] for a in w.agents])

    def test_cat_lap_and_dog_feet_follow_their_real_host(self):
        w=self.evening
        for p in w.hearth.pets:
            host=next(a for a in w.agents if a.id==p['host'])
            self.assertTrue(w.hearth.inside(host))
            x,y=w.hearth.record(host)['pos']
            offset=(.28,.18) if p['pose']=='lap' else {0:(.75,.70),1:(1.,-.40),2:(-.80,.45)}[p['id']]
            self.assertAlmostEqual(p['pos'][0],x+offset[0])
            self.assertAlmostEqual(p['pos'][1],y+offset[1])
        self.assertEqual(w.hearth.pets[1]['pose'],'lap')
        self.assertEqual(w.hearth.pets[0]['pose'],'curl')

    def test_warming_and_snacks_consume_real_food_once(self):
        w=deepcopy(self.evening)
        for a in w.agents:
            w.hearth.record(a)['cold']=80
            a.needs['hunger']=65
        before=sum(a.inventory['food'] for a in w.agents)+w.hearth.pantry
        eaten=w.metrics['eaten']
        Simulation(w).step()
        self.assertEqual(w.metrics['eaten']-eaten,10)
        self.assertEqual(before-sum(a.inventory['food'] for a in w.agents)-w.hearth.pantry,10)
        self.assertTrue(all(w.hearth.record(a)['cold']<80 for a in w.agents))
        self.assertGreaterEqual(w.hearth.pantry,0)

    def test_critical_food_shortage_can_end_stay_and_recovers_outside(self):
        w=deepcopy(self.evening);a=w.agents[0]
        for b in w.agents:b.inventory['food']=0
        w.hearth.pantry=0;a.needs['hunger']=99
        Simulation(w).step(100)
        self.assertFalse(w.hearth.inside(a))
        self.assertGreater(w.hearth.record(a)['cooldown'],w.tick)
        self.assertIsNone(w.hearth.record(a)['seat'])
        self.assertTrue(w.walkable(a.pos))

    def test_save_inside_restores_exact_actions_pets_food_and_commitments(self):
        w=deepcopy(self.evening)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'world.json';save(w,path);restored=load(path)
        self.assertEqual(canonical(w),canonical(restored))
        Simulation(w).step(650);Simulation(restored).step(650)
        self.assertEqual(canonical(w),canonical(restored))

    def test_seed_and_accelerated_batches_produce_identical_results(self):
        states=[]
        for batch in (1,5,20):
            w=enable_hearth(new_world(42));sim=Simulation(w)
            for _ in range(1000//batch):sim.step(batch)
            states.append(canonical(w))
        self.assertEqual(states[0],states[1]);self.assertEqual(states[1],states[2])

    def test_failed_trip_releases_lease_and_inside_residents_are_not_outdoor_greeting_targets(self):
        w=deepcopy(self.evening);a=w.agents[0]
        w.hearth.leave(w,a,'test')
        options=candidates(w,a)
        self.assertFalse(any(c['kind']=='greet' for c in options))
        a.action={'kind':'go_hearth'}
        self.assertTrue(w.hearth.reserve(a))
        fail(w,a,'test interrupted trip');Simulation(w).step()
        self.assertIsNone(w.hearth.record(a)['seat'])

    def test_room_paths_avoid_bodies_and_no_free_seat_does_not_steal(self):
        path=room_path((10,16),(10,5),[(10,7)])
        self.assertIsNotNone(path)
        self.assertNotIn([10,7],path)
        w=deepcopy(self.evening)
        extra=deepcopy(w.agents[0]);extra.id=99
        self.assertFalse(w.hearth.reserve(extra))
        self.assertEqual(len({r['seat'] for r in w.hearth.residents.values() if r['inside']}),10)

    def test_two_days_no_overlaps_and_walks_do_not_stall(self):
        w=deepcopy(self.evening);sim=Simulation(w)
        for _ in range(100):
            sim.step(40)
            people=[r for r in w.hearth.residents.values() if r['inside']]
            self.assertEqual(len({tuple(r['pos']) for r in people}),len(people))
            self.assertTrue(all(r['wait']<50 for r in people))
            self.assertTrue(all(w.walkable(a.pos) for a in w.agents))
            self.assertGreaterEqual(w.hearth.pantry,0)
            if all(p['pose']!='walk' for p in w.hearth.pets):
                self.assertTrue(all(sum((a['pos'][i]-b['pos'][i])**2 for i in (0,1))>.36
                                    for a in w.hearth.pets for b in w.hearth.pets if a['id']!=b['id']))

    def test_reasons_use_recorded_motives_and_real_indoor_phase(self):
        w=deepcopy(self.evening);a=w.agents[0]
        self.assertIn('うたた寝',explain(a))
        self.assertIn('暖炉',explain(a,dict(kind='go_hearth',motive='cold',parts={})))
        self.assertNotIn('友達',explain(a,dict(kind='go_hearth',motive='comfort',parts={})))

    def test_cold_outdoors_produces_a_feasible_return_candidate(self):
        w=deepcopy(self.evening);a=w.agents[0]
        w.hearth.leave(w,a,'test');w.tick=1900
        r=w.hearth.record(a);r['cold']=82;r['cooldown']=0
        choice=w.hearth.candidate(w,a)
        self.assertIsNotNone(choice)
        self.assertEqual(choice['motive'],'cold')
        self.assertEqual(choice['parts']['G'],1.)
        self.assertIn('冷え',explain(a,choice))


if __name__=='__main__':unittest.main()
