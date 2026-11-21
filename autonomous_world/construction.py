"""Stage 2: deterministic, single-owner building projects and atomic materials.

No interiors, furniture, crops, material sharing or cooperative labour yet.
Only reservation/commit/work mutate projects; the renderer reads snapshots.
"""
from collections import deque
from copy import deepcopy
from .pathfinding import astar

BLUEPRINTS = {
    'house': dict(name='小さな家',size=(3,3),cost=dict(wood=10,stone=6),work=144,solid=True),
    'large_house': dict(name='大きな家',size=(4,3),cost=dict(wood=18,stone=10),work=224,solid=True),
    'warehouse': dict(name='倉庫',size=(3,2),cost=dict(wood=8,stone=6),work=120,solid=True),
    'farm': dict(name='農場用地',size=(4,3),cost=dict(wood=6,stone=2),work=112,solid=False),
    'plaza': dict(name='広場',size=(3,3),cost=dict(wood=2,stone=8),work=96,solid=False),
    'road': dict(name='道',size=(3,1),cost=dict(wood=1,stone=3),work=40,solid=False),
}
EXTRA_BLUEPRINTS=dict(
    cabin=dict(name='小さな山小屋',size=(4,3),cost=dict(wood=18,stone=10),work=224,solid=True),
    cabin_garden=dict(name='小さな畑',size=(2,2),cost=dict(wood=4,stone=1),work=64,solid=False),
    woodshed=dict(name='薪置き場',size=(2,1),cost=dict(wood=4,stone=1),work=64,solid=True),
    cabin_store=dict(name='小さな物置',size=(2,2),cost=dict(wood=6,stone=3),work=96,solid=True))
BUILDING_SPECS={**BLUEPRINTS,**EXTRA_BLUEPRINTS}
STATUS = dict(materials='材料集め',building='建築中',paused='中断・再開待ち',complete='完成')


def footprint(kind, origin):
    width,height = BUILDING_SPECS[kind]['size']
    return {(origin[0]+x,origin[1]+y) for y in range(height) for x in range(width)}


def connected(world, extra=()):
    """Every remaining outdoor walkable tile must stay in one component."""
    excluded = set(extra)
    cells = {(x,y) for y in range(world.size) for x in range(world.size)
             if world.walkable((x,y)) and (x,y) not in excluded}
    if not cells:
        return False
    start = min(cells)
    reached = {start}
    queue = deque([start])
    while queue:
        x,y = queue.popleft()
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p in cells and p not in reached:
                reached.add(p)
                queue.append(p)
    return len(reached) == len(cells)


class Village:
    def __init__(self):
        self.projects = {}
        self.residents = {}
        self.homes = {}
        self.next_id = 1
        self.journal = []
        self.blocked = set()
        self.reserved = set()
        self.access = set()

    def state(self):
        return deepcopy(dict(projects=self.projects,residents=self.residents,homes=self.homes,
                             next_id=self.next_id,journal=self.journal))

    @classmethod
    def restore(cls, data):
        village = cls()
        for key in ('projects','residents','homes','next_id','journal'):
            setattr(village,key,deepcopy(data[key]))
        village.rebuild()
        return village

    def rebuild(self):
        self.blocked,self.reserved,self.access = set(),set(),set()
        for p in self.projects.values():
            cells = footprint(p['kind'],p['origin'])
            self.reserved.update(cells)
            if BUILDING_SPECS[p['kind']]['solid']:
                self.blocked.update(cells)
            self.access.add(tuple(p['work_pos']))

    def active(self, agent_id):
        return next((p for p in self.projects.values() if p['owner']==agent_id and p['status']!='complete' and not p.get('policy_held')),None)

    def desired(self, a):
        if self.active(a.id):
            return None
        state = self.residents[str(a.id)]
        if state['next_plan_tick'] > state.get('current_tick',0):
            return None
        if str(a.id) not in self.homes:
            return 'large_house' if a.personality['caution']>.65 and a.personality['diligence']>.4 else 'house'
        completed = [p for p in self.projects.values() if p['owner']==a.id and p['status']=='complete']
        if len(completed) >= 3:
            return None
        if (a.personality['diligence']>.5 or a.id%3==0) and not any(p['kind']=='warehouse' and p['owner']==a.id for p in self.projects.values()):
            return 'warehouse'
        preferred = ('farm','plaza','road') if a.personality['curiosity']>.6 else ('plaza','road','farm')
        for kind in preferred:
            if not any(p['kind']==kind for p in self.projects.values()):
                return kind
        if a.personality['curiosity']>.65 and not any(p['kind']=='large_house' and p['owner']==a.id for p in self.projects.values()):
            return 'large_house'
        return None

    def log(self, world, agent, project, stage, message):
        event = dict(tick=world.tick,agent=agent.id,project=project['id'] if project else None,
                     stage=stage,message=message,kind='construction',action='build')
        self.journal.append(event)
        self.journal[:] = self.journal[-1000:]
        world.log(agent,'construction',message,project=event['project'],stage=stage,action='build')

    def site_valid(self, world, kind, origin):
        if world.cabin and not world.cabin.allowed(world,kind,origin):
            return False
        cells = footprint(kind,origin)
        if cells & (self.reserved|self.access):
            return False
        if any(not world.walkable(p) or f'{p[0]},{p[1]}' in world.resources for p in cells):
            return False
        if any(tuple(a.pos) in cells for a in world.agents):
            return False
        w,h = BUILDING_SPECS[kind]['size']
        work_pos = (origin[0]+w//2,origin[1]+h)
        if not world.walkable(work_pos) or work_pos in self.reserved:
            return False
        if BUILDING_SPECS[kind]['solid'] and not connected(world,cells):
            return False
        return True

    def select_site(self, world, a, kind):
        # Bounded deterministic scan. Failed scans have a cooldown, not a loop.
        center=tuple(world.cabin.anchor) if world.cabin else a.pos
        radius=8 if world.cabin else 22
        locations = [(x,y) for y in range(max(1,center[1]-radius),min(world.size-1,center[1]+radius+1))
                     for x in range(max(1,center[0]-radius),min(world.size-1,center[0]+radius+1))]
        locations.sort(key=lambda p:(abs(p[0]-center[0])+abs(p[1]-center[1]),p[1],p[0]))
        for origin in locations[:900]:
            if self.site_valid(world,kind,origin):
                w,h = BUILDING_SPECS[kind]['size']
                work_pos = (origin[0]+w//2,origin[1]+h)
                path = astar(world,tuple(a.pos),work_pos)
                if path is not None:
                    return origin
        return None

    def reserve(self, world, a, kind, origin):
        if self.active(a.id):
            return None
        if not self.site_valid(world,kind,origin):
            return None
        spec = BUILDING_SPECS[kind]
        w,h = spec['size']
        project = dict(id=self.next_id,kind=kind,owner=a.id,origin=list(origin),
                       work_pos=[origin[0]+w//2,origin[1]+h],status='materials',
                       progress=0,total=spec['work'],paid=False,receipt={},created=world.tick,
                       last_work_tick=-1,completed=None,pause_reason='')
        self.next_id += 1
        self.projects[str(project['id'])] = project
        if world.cabin:world.cabin.on_reserved(world,project)
        self.rebuild()
        self.log(world,a,project,'reserved',spec['name']+'の建築場所を予約')
        return project

    def plan(self, world, a, kind):
        if self.active(a.id):
            return self.active(a.id)
        origin = self.select_site(world,a,kind)
        if origin is not None:
            return self.reserve(world,a,kind,origin)
        self.residents[str(a.id)]['next_plan_tick'] = world.tick+240
        self.log(world,a,None,'site_failed','安全な建築場所が見つからず、生活を続けてから再検討')
        return None

    def missing(self, a, p):
        if p['paid']:
            return {}
        return {kind:max(0,n-a.inventory[kind]) for kind,n in BUILDING_SPECS[p['kind']]['cost'].items() if a.inventory[kind]<n}

    def pause(self, world, a, reason):
        p = self.active(a.id)
        if p and p['paid'] and p['status'] != 'paused':
            p['status'] = 'paused'
            p['pause_reason'] = reason
            self.log(world,a,p,'paused','建築を中断：'+reason+'（材料・進捗は保持）')

    def work(self, world, a, project_id):
        """Returns (done, error). Payment and each tick of work are idempotent."""
        p = self.projects.get(str(project_id))
        if not p or p['owner'] != a.id:
            return False,'担当外の建築計画です'
        if p['status'] == 'complete':
            return True,None
        if tuple(a.pos) != tuple(p['work_pos']):
            return False,'建築作業地点に到着していません'
        if p['last_work_tick'] == world.tick:
            return False,None
        if not p['paid']:
            if self.missing(a,p):
                return False,'建築材料が不足しています'
            cost = BUILDING_SPECS[p['kind']]['cost']
            for kind,n in cost.items():
                a.inventory[kind] -= n
            p['paid'],p['receipt'] = True,dict(cost)
            self.log(world,a,p,'paid',BUILDING_SPECS[p['kind']]['name']+'の材料を一度だけ確定消費')
        if p['status'] == 'paused':
            self.log(world,a,p,'resumed','保持した進捗から建築を再開')
        p['status'],p['pause_reason'] = 'building',''
        p['progress'] += 1
        p['last_work_tick'] = world.tick
        if p['progress'] >= p['total']:
            p['progress'] = p['total']
            p['status'],p['completed'] = 'complete',world.tick
            if p['kind'] in ('house','large_house','cabin'):
                self.homes[str(a.id)] = p['id']
            self.log(world,a,p,'completed',BUILDING_SPECS[p['kind']]['name']+'が完成')
            return True,None
        return False,None


def enable_building(world):
    """Explicit v1 -> v2 migration. Never discards or resets classic state."""
    if world.village is None:
        world.village = Village()
        for a in world.agents:
            world.village.residents[str(a.id)] = dict(next_plan_tick=world.tick+a.id*8,current_tick=world.tick)
    return world


def new_world(seed=42, size=128, count=10):
    from .model import World
    return enable_building(World(seed,size,count))
