"""Serializable world state. No rendering or decision dependencies."""
from dataclasses import dataclass, field, asdict
import random
import heapq
from collections import deque

RESOURCES = ('food', 'wood', 'stone')
GOALS = ('collect', 'comfort', 'explore', 'social')


@dataclass
class Agent:
    id: int
    pos: tuple
    personality: dict
    goal: str
    needs: dict = field(default_factory=lambda: dict(hunger=15., fatigue=10., health=100., comfort=70., social=20., exploration=20.))
    inventory: dict = field(default_factory=lambda: dict(food=3, wood=0, stone=0))
    action: dict | None = None
    next_decision: int = 0
    memory: list = field(default_factory=list)
    visited: list = field(default_factory=list)
    reason: str = ''
    failures: int = 0


class World:
    def __init__(self, seed=42, size=128, count=10):
        self.seed, self.size, self.tick = seed, size, 0
        self.village = None  # Classic API worlds remain v1 until explicitly migrated.
        self.hearth = None
        self.cabin = None
        self.rng = random.Random(seed)
        self.tiles = []
        self.resources = {}
        self.events = deque(maxlen=1000)
        self.metrics = dict(harvested=0, eaten=0, greetings=0, failures=0)
        # Water patches do not partition the connected grass grid.
        for y in range(size):
            row = []
            for x in range(size):
                r = self.rng.random()
                terrain = 'water' if x % 8 in (3, 4) and y % 8 in (3, 4) else ('forest' if r < .30 else 'rock' if r < .43 else 'grass')
                row.append(terrain)
                kind = 'wood' if terrain == 'forest' else 'stone' if terrain == 'rock' else 'food'
                if terrain != 'water' and self.rng.random() < .22:
                    self.resources[f'{x},{y}'] = dict(kind=kind, amount=5, capacity=5)
            self.tiles.append(row)
        self.agents = []
        self.rebuild_resource_index()
        for i in range(count):
            pos = (size // 2 + i % 4, size // 2 + i // 4)
            if not self.walkable(pos):
                pos = (0, i % size)
            self.agents.append(Agent(i, pos, {k: self.rng.random() for k in ('sociability', 'curiosity', 'diligence', 'cooperation', 'caution')}, GOALS[i % 4], next_decision=i % 5))

    def walkable(self, pos):
        x, y = pos
        return (0 <= x < self.size and 0 <= y < self.size and self.tiles[y][x] != 'water'
                and (self.village is None or (x,y) not in self.village.blocked))

    def rebuild_resource_index(self):
        # Derived cache: coordinates never change, amounts remain authoritative.
        self.resource_index = {kind: [] for kind in RESOURCES}
        for key, r in self.resources.items():
            x,y = map(int,key.split(','))
            self.resource_index[r['kind']].append((x,y,key))

    def nearest_resources(self, pos, kind):
        x,y = pos
        return heapq.nsmallest(4, ((abs(rx-x)+abs(ry-y), key)
            for rx,ry,key in self.resource_index[kind] if self.resources[key]['amount'] > 0))

    def neighbours(self, pos):
        x, y = pos
        return [p for p in ((x-1,y), (x,y-1), (x,y+1), (x+1,y)) if self.walkable(p)]

    def log(self, agent, kind, message, **details):
        event = dict(tick=self.tick, agent=agent.id, kind=kind, message=message, **details)
        self.events.append(event)
        agent.memory.append(event.copy())
        agent.memory[:] = agent.memory[-30:]

    def state(self):
        data = dict(version=1, seed=self.seed, size=self.size, tick=self.tick, tiles=self.tiles,
                    resources=self.resources, agents=[asdict(a) for a in self.agents],
                    events=list(self.events), metrics=self.metrics, rng=self.rng.getstate())
        if self.village is not None:
            data.update(version=2,village=self.village.state())
        if self.hearth is not None:
            data.update(version=3,hearth=self.hearth.state())
        if self.cabin is not None:
            data.update(version=4,cabin=self.cabin.state())
        return data
