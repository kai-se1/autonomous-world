"""Fixed step engine: one tick is 0.25 simulated seconds."""
from .ai import choose
from .actions import execute, fail

DT = .25


class Simulation:
    def __init__(self, world, hooks=()):
        self.world = world
        self.hooks = hooks

    def step(self, count=1):
        w = self.world
        for _ in range(count):
            w.tick += 1
            if w.hearth:
                w.hearth.before_tick(w)
            if w.tick % 240 == 0:
                for resource in w.resources.values():
                    resource['amount'] = min(resource['capacity'], resource['amount']+1)
            for a in w.agents:
                if not w.walkable(a.pos):
                    # Repair corrupt/stale positions without allowing a permanent stall.
                    a.pos = next(( (x,y) for y in range(w.size) for x in range(w.size) if w.walkable((x,y))), (0,0))
                    fail(w, a, '通行不能位置から安全な場所に復帰')
                for key, rate in [('hunger', .12), ('fatigue', .08), ('social', .07), ('exploration', .06)]:
                    a.needs[key] = min(100, a.needs[key]+rate)
                a.needs['comfort'] = max(0, a.needs['comfort']-.035)
                a.needs['health'] = max(20, min(100, a.needs['health'] + (.025 if a.needs['hunger'] < 80 else -.05)))
                if w.hearth and w.hearth.inside(a):
                    w.hearth.step_resident(w,a)
                    continue
                if w.tick >= a.next_decision:
                    choose(w, a)
                    a.next_decision = w.tick + 8
                execute(w, a)
            if w.hearth:
                w.hearth.after_tick(w)
            for hook in self.hooks:
                hook.after_tick(w)
