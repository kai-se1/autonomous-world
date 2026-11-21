import json
import tempfile
import unittest
from pathlib import Path
from autonomous_world.model import World
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save, load
from autonomous_world.actions import execute
from autonomous_world.pathfinding import astar
from autonomous_world.ai import choose


def canonical(w):
    return json.dumps(w.state(),sort_keys=True)


class SimulationTests(unittest.TestCase):
    def test_long_run_invariants(self):
        w = World(42)
        sim = Simulation(w)
        for _ in range(100):
            sim.step(200)
            self.assertTrue(all(w.walkable(a.pos) for a in w.agents))
            self.assertTrue(all(0 <= r['amount'] <= r['capacity'] for r in w.resources.values()))
            self.assertTrue(all(all(v>=0 for v in a.inventory.values()) for a in w.agents))
            self.assertTrue(all(0<=v<=100 for a in w.agents for v in a.needs.values()))
        self.assertGreater(w.metrics['harvested'],0)
        self.assertGreater(w.metrics['greetings'],0)
        self.assertTrue(all(any(e['kind']=='decision' for e in a.memory) for a in w.agents))

    def test_determinism_and_speed_batching(self):
        states = []
        for speed in (1,5,20):
            w = World(17,32)
            sim = Simulation(w)
            for _ in range(1000//speed):
                sim.step(speed)
            states.append(canonical(w))
        self.assertEqual(states[0],states[1])
        self.assertEqual(states[1],states[2])

    def test_save_resume(self):
        w = World(7,32)
        Simulation(w).step(101)
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory)/'save.json'
            save(w,file)
            restored = load(file)
        self.assertEqual(canonical(w),canonical(restored))
        Simulation(w).step(300)
        Simulation(restored).step(300)
        self.assertEqual(canonical(w),canonical(restored))

    def test_no_double_harvest(self):
        w = World(1,16,2)
        w.resources['0,0'] = dict(kind='food',amount=1,capacity=5)
        for a in w.agents:
            a.pos = (0,0)
            a.action = dict(kind='gather',resource='food',remaining=1,age=0)
        before = sum(a.inventory['food'] for a in w.agents)
        for a in w.agents:
            execute(w,a)
        self.assertEqual(w.resources['0,0']['amount'],0)
        self.assertEqual(sum(a.inventory['food'] for a in w.agents),before+1)
        self.assertEqual(w.agents[1].memory[-1]['kind'],'failure')

    def test_recovery_and_invalid_path(self):
        w = World(2,16,1)
        a = w.agents[0]
        a.pos = (0,0)
        a.action = dict(kind='explore',path=[(3,3)],remaining=1,age=0)
        execute(w,a)
        self.assertIsNone(a.action)
        a.pos = (3,3)
        Simulation(w).step(30)
        self.assertTrue(w.walkable(a.pos))
        self.assertIsNotNone(a.action)

    def test_path_and_regeneration(self):
        w = World(1,16,0)
        path = astar(w,(0,0),(15,15))
        self.assertIsNotNone(path)
        self.assertTrue(all(w.walkable(p) for p in path))
        self.assertIsNone(astar(w,(0,0),(3,3)))
        w.resources['0,0'] = dict(kind='food',amount=0,capacity=5)
        Simulation(w).step(240)
        self.assertEqual(w.resources['0,0']['amount'],1)

    def test_decision_audit(self):
        w = World(1,16,1)
        Simulation(w).step(1)
        event = next(e for e in w.events if e['kind']=='decision')
        for candidate in event['scores']:
            p = candidate['parts']
            self.assertAlmostEqual(candidate['score'],.35*p['N']+.25*p['G']+.20*p['P']+.20*p['C']-p['D'])

    def test_commitment_and_emergency(self):
        w = World(3,16,1)
        a = w.agents[0]
        choose(w,a)
        action = a.action
        choose(w,a)
        self.assertIs(a.action,action)
        a.action = dict(kind='explore',score=-1,path=[],remaining=20,age=0)
        a.needs['hunger'] = 99
        choose(w,a)
        self.assertEqual(a.action['kind'],'eat')
        # A small score advantage cannot interrupt a committed action.
        a.action = dict(kind='explore',score=10,path=[],remaining=20,age=0)
        choose(w,a)
        self.assertEqual(a.action['kind'],'explore')


if __name__ == '__main__':
    unittest.main()
