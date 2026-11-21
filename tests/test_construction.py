"""Stage 2 material, reservation, interruption and deterministic persistence tests."""
import json
import tempfile
import unittest
from pathlib import Path
from autonomous_world.model import World, Agent
from autonomous_world.construction import new_world, enable_building, footprint, connected, BLUEPRINTS
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save, load
from autonomous_world.ai import choose
from autonomous_world.actions import execute
from autonomous_world.presentation import explain, format_event, recorded_choice


def canonical(w):
    return json.dumps(w.state(),sort_keys=True)


def planned(kind='house',count=1):
    w = new_world(42,32,count)
    a = w.agents[0]
    p = w.village.plan(w,a,kind)
    assert p is not None
    a.pos = tuple(p['work_pos'])
    return w,a,p


class ConstructionTests(unittest.TestCase):
    def test_six_blueprints_have_material_and_time_requirements(self):
        self.assertEqual(set(BLUEPRINTS),{'house','large_house','warehouse','farm','plaza','road'})
        for kind,spec in BLUEPRINTS.items():
            self.assertGreater(spec['work'],1)
            self.assertTrue(all(n>0 for n in spec['cost'].values()))
            self.assertEqual(len(footprint(kind,(0,0))),spec['size'][0]*spec['size'][1])

    def test_reservations_exclude_water_resources_residents_and_overlap(self):
        w,a,p = planned(count=2)
        cells = footprint(p['kind'],p['origin'])
        self.assertTrue(all(w.tiles[y][x]!='water' and f'{x},{y}' not in w.resources for x,y in cells))
        self.assertFalse(any(tuple(a.pos) in cells for a in w.agents))
        self.assertFalse(w.village.site_valid(w,'house',p['origin']))
        self.assertIsNone(w.village.reserve(w,w.agents[1],'house',p['origin']))
        self.assertIsNone(w.village.reserve(w,a,'warehouse',(0,0)))
        self.assertEqual(len(w.village.projects),1)
        self.assertTrue(w.walkable(tuple(p['work_pos'])))

    def test_building_cannot_cut_the_only_corridor(self):
        w = new_world(1,12,1)
        w.tiles = [['grass']*12 for _ in range(12)]
        w.resources.clear()
        w.rebuild_resource_index()
        w.agents[0].pos = (1,1)
        for x in range(12):
            if x not in (4,5,6):
                w.tiles[5][x] = 'water'
        cells = footprint('house',(4,4))
        self.assertTrue(all(w.walkable(c) for c in cells))
        self.assertTrue(w.walkable((5,7)))
        self.assertTrue(connected(w))
        self.assertFalse(connected(w,cells))
        self.assertFalse(w.village.site_valid(w,'house',(4,4)))

    def test_payment_all_or_nothing_and_exactly_once(self):
        w,a,p = planned()
        a.inventory.update(wood=10,stone=5)
        before = a.inventory.copy()
        done,error = w.village.work(w,a,p['id'])
        self.assertFalse(done)
        self.assertTrue(error)
        self.assertEqual(a.inventory,before)
        self.assertFalse(p['paid'])
        a.inventory.update(wood=15,stone=13)
        _,error = w.village.work(w,a,p['id'])
        self.assertIsNone(error)
        self.assertEqual(p['receipt'],BLUEPRINTS['house']['cost'])
        self.assertEqual((a.inventory['wood'],a.inventory['stone']),(5,7))
        w.village.work(w,a,p['id'])
        self.assertEqual(p['progress'],1)
        w.tick += 1
        w.village.work(w,a,p['id'])
        self.assertEqual(p['progress'],2)
        self.assertEqual((a.inventory['wood'],a.inventory['stone']),(5,7))

    def test_other_agent_cannot_spend_or_advance_owners_project(self):
        w,a,p = planned(count=2)
        b = w.agents[1]
        b.pos = tuple(p['work_pos'])
        b.inventory.update(wood=100,stone=100)
        before = canonical(w)
        done,error = w.village.work(w,b,p['id'])
        self.assertFalse(done)
        self.assertTrue(error)
        self.assertEqual(before,canonical(w))

    def test_completion_takes_real_work_and_never_pays_twice(self):
        w,a,p = planned()
        a.inventory.update(BLUEPRINTS['house']['cost'])
        for tick in range(p['total']):
            w.tick = tick
            done,error = w.village.work(w,a,p['id'])
            self.assertIsNone(error)
            self.assertEqual(done,tick==p['total']-1)
        self.assertEqual(w.village.homes[str(a.id)],p['id'])
        before = canonical(w)
        self.assertEqual(w.village.work(w,a,p['id']),(True,None))
        self.assertEqual(before,canonical(w))

    def test_emergency_pause_and_resume_retains_materials_and_progress(self):
        w,a,p = planned()
        a.inventory.update(wood=10,stone=6,food=5)
        w.village.work(w,a,p['id'])
        progress = p['progress']
        a.action = dict(kind='build',project=p['id'],score=.9,parts={},remaining=32,age=2,path=[])
        a.needs['hunger'] = 95
        choose(w,a)
        self.assertEqual(a.action['kind'],'eat')
        self.assertEqual(p['status'],'paused')
        self.assertEqual(p['progress'],progress)
        for _ in range(2):
            w.tick += 1
            execute(w,a)
        choose(w,a)
        self.assertEqual(a.action['kind'],'build')
        w.tick += 1
        execute(w,a)
        self.assertEqual(p['progress'],progress+1)
        self.assertEqual((a.inventory['wood'],a.inventory['stone']),(0,0))
        self.assertIn('resumed',[e['stage'] for e in w.village.journal])

    def test_failed_path_recovers_without_losing_project(self):
        w,a,p = planned()
        a.inventory.update(wood=10,stone=6)
        w.village.work(w,a,p['id'])
        a.action = dict(kind='build',project=p['id'],score=.9,path=[(-1,-1)],remaining=32,age=1)
        execute(w,a)
        self.assertIsNone(a.action)
        self.assertEqual(p['status'],'paused')
        self.assertEqual(p['progress'],1)
        choose(w,a)
        self.assertEqual(a.action['kind'],'build')
        w.tick += 1
        execute(w,a)
        self.assertEqual(p['progress'],2)

    def test_v2_save_resume_midwork_exact(self):
        w = new_world(7,32,4)
        Simulation(w).step(180)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'save.json'
            save(w,path)
            restored = load(path)
        self.assertEqual(w.state()['version'],2)
        self.assertEqual(canonical(w),canonical(restored))
        Simulation(w).step(350)
        Simulation(restored).step(350)
        self.assertEqual(canonical(w),canonical(restored))
        self.assertEqual(w.village.blocked,restored.village.blocked)

    def test_legacy_migration_preserves_rng_agents_map_and_time(self):
        w = World(9,32,3)
        Simulation(w).step(33)
        before = w.state()
        enable_building(w)
        after = w.state()
        self.assertEqual(after['version'],2)
        for key,value in before.items():
            if key!='version':
                self.assertEqual(value,after[key])
        self.assertIs(enable_building(w),w)
        self.assertEqual(after,w.state())

    def test_seed_and_speed_batches_match_with_buildings(self):
        states = []
        for batch in (1,5,20):
            w = new_world(17,32,4)
            sim = Simulation(w)
            for _ in range(800//batch):
                sim.step(batch)
            states.append(canonical(w))
            self.assertGreater(len(w.village.homes),0)
        self.assertEqual(states[0],states[1])
        self.assertEqual(states[1],states[2])

    def test_ten_agents_autonomously_complete_all_types_and_keep_routes(self):
        w = new_world()
        sim = Simulation(w)
        for _ in range(10):
            sim.step(100)
            self.assertTrue(all(w.walkable(a.pos) for a in w.agents))
            self.assertTrue(all(all(v>=0 for v in a.inventory.values()) for a in w.agents))
            self.assertTrue(all(0<=r['amount']<=r['capacity'] for r in w.resources.values()))
        self.assertEqual(len(w.village.homes),10)
        self.assertEqual({p['kind'] for p in w.village.projects.values() if p['status']=='complete'},set(BLUEPRINTS))
        self.assertTrue(connected(w))
        occupied = set()
        for p in w.village.projects.values():
            cells = footprint(p['kind'],p['origin'])
            self.assertFalse(cells & occupied)
            occupied.update(cells)
            self.assertTrue(w.walkable(tuple(p['work_pos'])))
            self.assertTrue(p['paid'])
        self.assertTrue(all(a.memory and w.tick-a.memory[-1]['tick']<500 for a in w.agents))

    def test_open_structures_do_not_block_walking(self):
        for kind in ('farm','plaza','road'):
            w,a,p = planned(kind)
            self.assertTrue(all(w.walkable(c) for c in footprint(kind,p['origin'])))
        w,a,p = planned('house')
        self.assertTrue(all(not w.walkable(c) for c in footprint('house',p['origin'])))

    def test_no_site_failure_has_cooldown_and_life_continues(self):
        w = new_world(1,16,1)
        # The terrain stays walkable but every tile is a protected resource.
        w.resources = {f'{x},{y}':dict(kind='food',amount=5,capacity=5) for y in range(16) for x in range(16) if w.walkable((x,y))}
        w.rebuild_resource_index()
        self.assertIsNone(w.village.plan(w,w.agents[0],'house'))
        self.assertGreater(w.village.residents['0']['next_plan_tick'],w.tick)
        Simulation(w).step(60)
        self.assertTrue(w.agents[0].memory)
        self.assertTrue(w.walkable(w.agents[0].pos))
        self.assertFalse(w.village.projects)

    def test_reason_and_log_use_actual_project_and_exact_candidate(self):
        w,a,p = planned()
        choose(w,a)
        self.assertEqual(a.action['kind'],'gather')
        self.assertIn('小さな家',explain(a))
        self.assertIn('材料',explain(a))
        self.assertNotIn('家具',explain(a))
        event = next(e for e in reversed(a.memory) if e['kind']=='decision')
        self.assertEqual(recorded_choice(event)['project'],p['id'])
        for event in w.village.journal:
            self.assertIn('ハル',format_event(event))
