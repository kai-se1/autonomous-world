"""Transient observer state, camera and settings, separate from game saves."""
import json
import math
from pathlib import Path
from .presentation import activity, short_speech

DEFAULTS = dict(icons=True, bubbles=True, names=True, fps=True, logs=True, follow=False, zoom=32)


def load_settings(path):
    settings = DEFAULTS.copy()
    try:
        data = json.loads(Path(path).read_text(encoding='utf8'))
        if not isinstance(data,dict):
            return settings
        for key in DEFAULTS:
            if key == 'zoom':
                if type(data.get(key)) is int:
                    settings[key] = min(48,max(16,data[key]))
            elif type(data.get(key)) is bool:
                settings[key] = data[key]
    except (OSError, ValueError, TypeError):
        pass
    return settings


def close_zoom(width):
    """Frame about 22 tiles, using integer pixels and four-pixel zoom steps."""
    return max(16,min(96,round(width/22/4)*4))


def load_framing(path, width):
    """Migrate old display files without changing the legacy flags API."""
    default = close_zoom(width)
    try:
        data = json.loads(Path(path).read_text(encoding='utf8'))
        profile = data.get('framing',{}) if isinstance(data,dict) else {}
        if profile.get('version') == 4 and type(profile.get('detail_zoom')) is int:
            return max(16,min(96,profile['detail_zoom']))
    except (OSError,ValueError,TypeError,AttributeError):
        pass
    return default


def save_settings(path, settings, detail_zoom=None):
    data = {k:settings[k] for k in DEFAULTS}
    if detail_zoom is not None:
        data['framing'] = dict(version=4,detail_zoom=detail_zoom)
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')


def resident_focus(agents, size):
    """Center the largest local group, not empty space between remote groups."""
    if not agents:
        return size/2,size/2
    groups = [[b for b in agents if abs(a.pos[0]-b.pos[0])+abs(a.pos[1]-b.pos[1]) <= 8] for a in agents]
    group = max(groups,key=len)
    return (sum(a.pos[0]+.5 for a in group)/len(group),sum(a.pos[1]+.5 for a in group)/len(group))


def scene_focus(world):
    """Find a lived-in neighborhood without changing world state or RNG."""
    village = getattr(world, 'village', None)
    if not village or not village.projects:
        return resident_focus(world.agents, world.size)
    points = [(a.pos[0]+.5,a.pos[1]+.5,3) for a in world.agents]
    from .construction import BUILDING_SPECS as BLUEPRINTS
    for project in village.projects.values():
        w,h = BLUEPRINTS[project['kind']]['size']
        x,y = project['origin']
        points.append((x+w/2,y+h/2,2))
    groups = [[p for p in points if abs(p[0]-x)<=8 and abs(p[1]-y)<=6] for x,y,_ in points]
    group = max(groups,key=lambda g:sum(p[2] for p in g))
    weight = sum(p[2] for p in group)
    return sum(p[0]*p[2] for p in group)/weight,sum(p[1]*p[2] for p in group)/weight


class Camera:
    def __init__(self, size, width, height, zoom=32):
        self.size, self.width, self.height, self.zoom = size, width, height, zoom
        self.x, self.y = size/2, size/2
        self.overview = False
        self.lens = None
        self.clamp()

    def clamp(self):
        halfx, halfy = self.width/self.zoom/2, self.height/self.zoom/2
        self.x = self.size/2 if halfx*2 >= self.size else max(halfx,min(self.size-halfx,self.x))
        self.y = self.size/2 if halfy*2 >= self.size else max(halfy,min(self.size-halfy,self.y))

    def project(self, pos):
        if self.lens and not self.overview:
            return self.project_display(self.lens.forward(pos))
        return ((pos[0]-self.x)*self.zoom+self.width/2,
                (pos[1]-self.y)*self.zoom+self.height/2)

    def unproject(self, pos):
        if self.lens and not self.overview:
            cx,cy=self.lens.forward((self.x,self.y))
            return self.lens.inverse((cx+(pos[0]-self.width/2)/self.zoom,cy+(pos[1]-self.height/2)/self.zoom))
        return ((pos[0]-self.width/2)/self.zoom+self.x,
                (pos[1]-self.height/2)/self.zoom+self.y)

    def project_display(self,pos):
        cx,cy=self.lens.forward((self.x,self.y)) if self.lens and not self.overview else (self.x,self.y)
        return (pos[0]-cx)*self.zoom+self.width/2,(pos[1]-cy)*self.zoom+self.height/2

    def pan(self, dx, dy):
        if self.lens and not self.overview:
            self.x,self.y=self.unproject((self.width/2-dx,self.height/2-dy));self.clamp();return
        self.x -= dx/self.zoom
        self.y -= dy/self.zoom
        self.clamp()

    def follow(self, pos, dt):
        factor = 1-math.exp(-7*max(0,dt))
        self.x += (pos[0]-self.x)*factor
        self.y += (pos[1]-self.y)*factor
        self.clamp()

    def set_zoom(self, zoom, anchor):
        before = self.unproject(anchor)
        self.zoom = max(16,min(96,zoom))
        self.overview = False
        after = self.unproject(anchor)
        self.x += before[0]-after[0]
        self.y += before[1]-after[1]
        self.clamp()

    def reset(self):
        self.x = self.y = self.size/2
        self.clamp()

    def fit_world(self):
        self.zoom = max(1,min(self.width//self.size,self.height//self.size))
        self.overview = True
        self.reset()

    def bounds(self):
        if self.lens and not self.overview:
            points=[self.unproject(p) for p in ((0,0),(self.width,0),(0,self.height),(self.width,self.height))]
            return max(0,int(min(p[0] for p in points))-3),max(0,int(min(p[1] for p in points))-3),min(self.size,math.ceil(max(p[0] for p in points))+3),min(self.size,math.ceil(max(p[1] for p in points))+3)
        x,y = self.unproject((0,0))
        return (max(0,int(x)-2), max(0,int(y)-3),
                min(self.size,math.ceil(x+self.width/self.zoom)+2),
                min(self.size,math.ceil(y+self.height/self.zoom)+3))


class Observer:
    def __init__(self, world):
        self.previous = {a.id:tuple(a.pos) for a in world.agents}
        self.directions = {a.id:'down' for a in world.agents}
        self.snapshots = {}
        self.stages = {a.id:activity(a) for a in world.agents}
        self.bubbles = {}
        self.last_speech = {}
        self.last_at = {}
        self.last_global = -10.

    def before_step(self, world):
        self.previous = {a.id:tuple(a.pos) for a in world.agents}

    def after_step(self, world):
        for a in world.agents:
            old = self.previous.get(a.id,tuple(a.pos))
            dx,dy = a.pos[0]-old[0], a.pos[1]-old[1]
            if dx or dy:
                self.directions[a.id] = ('right' if dx > 0 else 'left') if dx else ('down' if dy > 0 else 'up')
            if a.action and a.action.get('age') == 1:
                choice = {k:v for k,v in a.action.items() if k not in ('path','age','remaining')}
                self.snapshots[a.id] = dict(needs=a.needs.copy(),inventory=a.inventory.copy(),tick=world.tick,candidate=choice)

    def position(self, a, alpha):
        old = self.previous.get(a.id,tuple(a.pos))
        alpha = max(0.,min(1.,alpha))
        return (old[0]+(a.pos[0]-old[0])*alpha+.5,
                old[1]+(a.pos[1]-old[1])*alpha+.78)

    def visible_activity(self, a, alpha):
        old = self.previous.get(a.id,tuple(a.pos))
        if old != tuple(a.pos) and alpha < 1:
            return 'move'
        return activity(a)

    def update_bubbles(self, world, now, alpha=1):
        by_id = {a.id:a for a in world.agents}
        self.bubbles = {i:b for i,b in self.bubbles.items()
                        if i in by_id and b['until'] > now
                        and b['stage'] == self.visible_activity(by_id[i],alpha)}
        for a in world.agents:
            stage = self.visible_activity(a,alpha)
            changed = self.stages.get(a.id) != stage
            self.stages[a.id] = stage
            if not changed or stage == 'idle' or len(self.bubbles) >= 3 or now-self.last_global < .7:
                continue
            message = short_speech(stage,a.action)
            if not message or now-self.last_at.get(a.id,-100) < 6:
                continue
            if self.last_speech.get(a.id) == message:
                continue
            self.bubbles[a.id] = dict(text=message,until=now+2.2,stage=stage)
            self.last_speech[a.id] = message
            self.last_at[a.id] = now
            self.last_global = now


def place_bubble(anchor, size, viewport, occupied):
    """Fit on screen and avoid previously placed bubbles; None means defer."""
    import pygame
    w,h = size
    x,y = anchor
    for offset in (0,-h-7,h+7,-2*h-14):
        rect = pygame.Rect(round(x-w/2),round(y-h+offset),w,h)
        rect.clamp_ip(viewport.inflate(-8,-8))
        if not any(rect.inflate(5,5).colliderect(other) for other in occupied):
            occupied.append(rect)
            return rect
    return None
