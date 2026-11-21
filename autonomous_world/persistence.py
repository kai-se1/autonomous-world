"""Versioned JSON snapshots including RNG and actions for exact continuation."""
import json
import os
from collections import deque
from pathlib import Path
from .model import World, Agent


def save(world, filename):
    target = Path(filename)
    temp = target.with_suffix(target.suffix+'.tmp')
    temp.write_text(json.dumps(world.state(), ensure_ascii=False), encoding='utf-8')
    os.replace(temp, target)


def load(filename):
    data = json.loads(Path(filename).read_text(encoding='utf-8'))
    if data.get('version') not in (1,2,3,4):
        raise ValueError('未対応のセーブ形式です')
    w = World(data['seed'], data['size'], 0)
    for key in ('tick', 'tiles', 'resources', 'metrics'):
        setattr(w, key, data[key])
    w.rebuild_resource_index()
    w.agents = [Agent(**a) for a in data['agents']]
    for a in w.agents:
        a.pos = tuple(a.pos)
    w.events = deque(data['events'], maxlen=1000)
    def tuples(v):
        return tuple(tuples(x) for x in v) if isinstance(v, list) else v
    w.rng.setstate(tuples(data['rng']))
    if data['version'] >= 2:
        from .construction import Village
        w.village = Village.restore(data['village'])
    if data['version'] >= 3:
        from .hearth import Hearth
        w.hearth = Hearth.restore(data['hearth'])
    if data['version'] >= 4:
        from .cabin import Cabin
        w.cabin = Cabin.restore(data['cabin'])
    return w
