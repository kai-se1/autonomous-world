import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from autonomous_world.model import World
from autonomous_world.construction import new_world,BUILDING_SPECS,connected
from autonomous_world.hearth import enable_hearth
from autonomous_world.cabin import enable_cabin
from autonomous_world import cabin_layout as L
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save,load
from autonomous_world.game_clock import hour,period,darkness

def canonical(w):return json.dumps(w.state(),sort_keys=True)

class CabinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=enable_cabin(World());Simulation(cls.scene).step(500)

    def test_small_layout_has_ten_distinct_beds_seats_and_clear_paths(self):
        self.assertEqual(len(set(L.SEATS)),10);self.assertEqual(len(set(L.BEDS)),10)
        self.assertLess(L.WIDTH*L.HEIGHT,20*18)
        for target in L.SEATS+L.BEDS+(L.COOK,):
            route=L.path(L.DOOR,target)
            self.assertIsNotNone(route)
            self.assertFalse(any(tuple(p) in L.BLOCKED for p in route))

    def test_all_ten_and_pets_enter_cook_eat_rest_sleep_and_leave_without_stalls(self):
        w=enable_cabin(World());sim=Simulation(w);seen={a.id:set() for a in w.agents}
        for _ in range(5000):
            sim.step()
            people=[r for r in w.hearth.residents.values() if r['inside']]
            self.assertEqual(len({tuple(r['pos']) for r in people}),len(people))
            self.assertTrue(all(r['wait']<80 for r in people))
            for a in w.agents:
                seen[a.id].add(w.hearth.record(a)['phase'])
                self.assertTrue(w.walkable(a.pos))
        for phases in seen.values():self.assertTrue({'snug','sleep','room_meal','outside'}<=phases)
        self.assertTrue(any('cook' in phases for phases in seen.values()))
        self.assertEqual(len(w.hearth.pets),3)
        self.assertGreater(w.hearth.entries,10)
        self.assertGreater(w.cabin.kitchen['batches'],0)

    def test_building_and_improvement_caps_keep_the_homestead_compact(self):
        w=enable_cabin(World());Simulation(w).step(5000)
        self.assertEqual(len(w.village.projects),4)
        self.assertEqual(set(w.cabin.roles),{'main','garden','woodshed','store'})
        for p in w.village.projects.values():
            self.assertEqual(p['status'],'complete')
            self.assertTrue(w.cabin.radius(p['origin'],BUILDING_SPECS[p['kind']]['size']))
        self.assertEqual(w.cabin.upgrades,dict(insulation=3,storage=3,furnishings=3))
        self.assertTrue(connected(w))
        before=deepcopy(w.village.projects);Simulation(w).step(1000)
        self.assertEqual(before,w.village.projects)
        self.assertIsNone(w.cabin.improvement)

    def test_new_dispersed_houses_duplicates_and_distant_auxiliaries_are_rejected(self):
        w=deepcopy(self.scene);a=w.agents[1]
        self.assertFalse(w.village.site_valid(w,'large_house',(2,2)))
        self.assertFalse(w.village.site_valid(w,'cabin',(2,2)))
        self.assertIsNone(w.village.reserve(w,a,'cabin_store',(2,2)))

    def test_legacy_migration_preserves_agents_materials_rng_and_building_receipts(self):
        for old in (World(42),new_world(42),enable_hearth(new_world(42))):
            Simulation(old).step(300)
            before=deepcopy(old.state());rng=old.rng.getstate()
            with tempfile.TemporaryDirectory() as directory:
                p=Path(directory)/'old.json';save(old,p);w=load(p)
            enable_cabin(w)
            self.assertEqual(w.rng.getstate(),rng)
            self.assertEqual(w.tiles,before['tiles']);self.assertEqual(w.resources,before['resources'])
            self.assertEqual(w.tick,before['tick'])
            for previous,a in zip(before['agents'],w.agents):
                self.assertEqual(a.pos,tuple(previous['pos']));self.assertEqual(a.inventory,previous['inventory'])
                self.assertEqual(a.personality,previous['personality']);self.assertEqual(a.needs,previous['needs'])
            for key,p in before.get('village',{}).get('projects',{}).items():
                for field in ('origin','owner','progress','total','paid','receipt','created'):
                    self.assertEqual(w.village.projects[key][field],p[field])
            for key,r in before.get('hearth',{}).get('residents',{}).items():
                for field in ('inside','cold','entered','until'):self.assertEqual(w.hearth.residents[key][field],r[field])
            snapshot=canonical(w);enable_cabin(w);self.assertEqual(snapshot,canonical(w))

    def test_v4_save_during_cooking_and_improvements_resumes_exactly(self):
        w=enable_cabin(World());sim=Simulation(w)
        for _ in range(800):
            sim.step()
            if w.cabin.kitchen['batch'] and w.cabin.kitchen['batch']['progress']>=6:break
        self.assertIsNotNone(w.cabin.kitchen['batch'])
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'world.json';save(w,p);restored=load(p)
        self.assertEqual(canonical(w),canonical(restored))
        Simulation(w).step(1800);Simulation(restored).step(1800)
        self.assertEqual(canonical(w),canonical(restored))

    def test_paid_cooking_is_atomic_and_reserves_real_food(self):
        w=deepcopy(self.scene);a=w.agents[0];r=w.hearth.record(a);r['pos']=list(L.COOK)
        k=w.cabin.kitchen;k.update(chef=a.id,batch=None,servings=0,last_tick=-1)
        w.hearth.pantry=10;k['fuel']=2
        oldbatches=k['batches'];oldraw=k['raw_used'];oldfuel=k['fuel_used']
        w.cabin.cook_tick(w,a);w.cabin.cook_tick(w,a)
        self.assertEqual(w.hearth.pantry,0);self.assertEqual(k['fuel'],1)
        self.assertEqual(k['batch']['progress'],1)
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'pot.json';save(w,p);w=load(p);a=w.agents[0];k=w.cabin.kitchen
        for _ in range(31):w.tick+=1;w.cabin.cook_tick(w,a)
        self.assertEqual(k['servings'],10);self.assertEqual(k['batches'],oldbatches+1)
        self.assertEqual(k['raw_used'],oldraw+10);self.assertEqual(k['fuel_used'],oldfuel+1)
        self.assertEqual(w.hearth.pantry,0);self.assertEqual(k['fuel'],1)

    def test_clock_period_boundaries_and_daylight_are_shared_and_smooth(self):
        w=World(42,16,0)
        for tick,key in ((1399,'night'),(1400,'morning'),(1800,'day'),(200,'evening'),(600,'night')):
            w.tick=tick;self.assertEqual(period(w),key)
        values=[]
        for tick in range(2400):w.tick=tick;values.append(darkness(w))
        self.assertTrue(all(0<=v<=38 for v in values))
        self.assertLessEqual(max(abs(a-b) for a,b in zip(values,values[1:])),1)
        self.assertEqual(hour(w),w.hearth.hour(w) if w.hearth else (16+w.tick/100)%24)

    def test_accelerated_batches_are_deterministic(self):
        states=[]
        for batch in (1,5,20):
            w=deepcopy(self.scene);sim=Simulation(w)
            for _ in range(1000//batch):sim.step(batch)
            states.append(canonical(w))
        self.assertEqual(states[0],states[1]);self.assertEqual(states[1],states[2])

    def test_improvement_payment_and_progress_survive_interruptions(self):
        w=deepcopy(self.scene);a=w.agents[0]
        w.cabin.improvement=dict(kind='insulation',owner=a.id,progress=0,total=72,paid=False,receipt={},last_tick=-1)
        a.pos=tuple(w.cabin.main(w)['work_pos']);a.inventory.update(wood=20,stone=20)
        w.cabin.work_improvement(w,a);w.cabin.work_improvement(w,a)
        self.assertEqual(w.cabin.improvement['progress'],1)
        self.assertEqual(a.inventory['wood'],16);self.assertEqual(a.inventory['stone'],18)
        for _ in range(71):w.tick+=1;w.cabin.work_improvement(w,a)
        self.assertEqual(w.cabin.upgrades['insulation'],1)
        self.assertEqual(a.inventory['wood'],16);self.assertIsNone(w.cabin.improvement)
