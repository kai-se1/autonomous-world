"""One real-time audio director. Does not mutate simulation or its RNG."""
import json
import math
from pathlib import Path
from .game_clock import period

DEFAULTS=dict(music=.18,environment=.16,effects=.16)
ASSETS=Path(__file__).resolve().parents[1]/'assets/audio'

def preferences(path,legacy=None):
    result=dict(DEFAULTS,muted={key:False for key in DEFAULTS})
    for source in (legacy,path):
        if not source:continue
        try:
            data=json.loads(Path(source).read_text(encoding='utf8'))
            if not isinstance(data,dict):continue
            data=data.get('audio',data)
            if not isinstance(data,dict):continue
            for key,old in (('music','bgm'),('environment','ambient'),('effects','sfx')):
                value=data.get(key,data.get(old))
                if type(value) in (int,float) and math.isfinite(value):result[key]=max(0.,min(1.,value))
            if isinstance(data.get('muted'),dict):
                for key in DEFAULTS:
                    if type(data['muted'].get(key)) is bool:result['muted'][key]=data['muted'][key]
        except (OSError,ValueError,TypeError):pass
    return result


class MusicSchedule:
    """Track completion -> silence -> latest period. No period-change queue."""
    def __init__(self):
        self.current=None;self.ends=0.;self.next_at=2.;self.count=0

    def due(self,now,current_period,enabled=True):
        if self.current and now>=self.ends:
            self.current=None;self.next_at=now+18+(self.count%3)*7
        return current_period if enabled and self.current is None and now>=self.next_at else None

    def start(self,now,current_period,duration):
        self.current=current_period;self.ends=now+duration;self.count+=1


class AudioDirector:
    def __init__(self,path,legacy=None,assets=ASSETS):
        self.path=Path(path);self.prefs=preferences(path,legacy);self.assets=Path(assets)
        self.schedule=MusicSchedule();self.cache={};self.failed=set();self.errors=[]
        self.loops={};self.last={};self.previous={};self.world_id=None
        self.now=0.;self.next_pet=38.;self.take=0;self.enabled=False;self.played=[]
        try:
            import pygame
            self.pygame=pygame
            if not pygame.mixer.get_init():pygame.mixer.init(frequency=22050,size=-16,channels=2,buffer=1024)
            pygame.mixer.set_num_channels(12)
            self.channels=[pygame.mixer.Channel(i) for i in range(12)]
            self.enabled=True
        except Exception as error:self.errors.append(str(error))

    def sound(self,key):
        if key in self.failed or not self.enabled:return None
        if key not in self.cache:
            try:self.cache[key]=self.pygame.mixer.Sound(str(self.assets/(key+'.wav')))
            except Exception as error:self.failed.add(key);self.errors.append(f'{key}: {error}');return None
        return self.cache[key]

    def level(self,group):
        return 0. if self.prefs['muted'][group] else self.prefs[group]

    def adjust(self,group,operation):
        if operation=='mute':self.prefs['muted'][group]=not self.prefs['muted'][group]
        else:self.prefs[group]=round(max(0.,min(1.,self.prefs[group]+(.05 if operation=='+' else -.05))),2)
        if self.enabled and operation=='mute' and self.prefs['muted'][group]:
            if group=='environment':
                for channel in self.channels[1:7]:channel.set_volume(0.,0.)
            elif group=='effects':
                for channel in self.channels[7:11]:channel.stop()
            else:self.channels[0].set_volume(0.)
        self.save()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            self.path.write_text(json.dumps(dict(version=1,**self.prefs),indent=2),encoding='utf8')
        except OSError:pass

    def spatial(self,app,pos,indoor=False):
        camera,view=app.camera,app.viewport
        if camera.overview:return 0.,0.
        if indoor:
            if not camera.lens:return 0.,0.
            x,y=camera.project_display(camera.lens.indoor(pos))
        else:x,y=camera.project(pos)
        x+=view.x;y+=view.y
        if not view.inflate(48,48).collidepoint(x,y):return 0.,0.
        distance=math.hypot((x-view.centerx)/max(1,view.width/2),(y-view.centery)/max(1,view.height/2))
        gain=max(0.,1-distance*.6)*min(1.,(camera.zoom/44)**2)
        pan=max(-.75,min(.75,(x-view.centerx)/max(1,view.width/2)))
        return gain,pan

    def loop(self,key,index,gain,pan,elapsed):
        channel=self.channels[index]
        state=self.loops.setdefault(key,dict(gain=0.,pan=0.))
        state['gain']+=(gain-state['gain'])*(1-math.exp(-max(0,elapsed)*3))
        state['pan']+=(pan-state['pan'])*(1-math.exp(-max(0,elapsed)*4))
        value=state['gain']*self.level('environment')
        if value<.0004:
            channel.set_volume(0.,0.)
            if gain==0 and channel.get_busy():channel.stop()
            return
        if not channel.get_busy():
            source=self.sound(key)
            if source is None:return
            channel.play(source,loops=-1,fade_ms=1000)
        channel.set_volume(value*(1-max(0,state['pan'])),value*(1+min(0,state['pan'])))

    def effect(self,key,gain=1.,pan=0.,cooldown=.8,group=None):
        group=group or key
        if not self.enabled or gain<=.01 or self.now-self.last.get(group,-100)<cooldown:return
        channel=next((c for c in self.channels[7:11] if not c.get_busy()),None)
        if channel is None:return
        source=self.sound(key)
        if source is None:return
        value=gain*self.level('effects')
        if value<=0:return
        channel.set_volume(value*(1-max(0,pan)),value*(1+min(0,pan)))
        channel.play(source,fade_ms=12);self.last[group]=self.now
        self.played.append((self.now,key));self.played[:]=self.played[-100:]

    def update(self,app,elapsed):
        self.now+=max(0,elapsed)
        if not self.enabled:return
        w=app.world;c=w.cabin;h=w.hearth
        music=self.schedule.due(self.now,period(w),self.level('music')>0)
        if music and not self.channels[0].get_busy():
            source=self.sound('bgm-'+music)
            if source:
                self.channels[0].play(source,fade_ms=2500);self.schedule.start(self.now,music,source.get_length())
            else:self.schedule.next_at=self.now+30
        self.channels[0].set_volume(self.level('music'))
        if c is None:return
        fire,pan=self.spatial(app,(8,1.7),True)
        pot,ppan=self.spatial(app,(12,3.4),True)
        pet=max((self.spatial(app,p['pos'],True)[0] for p in h.pets if p['kind']=='cat' and p['pose'] in ('lap','curl') and p['host'] is not None),default=0.)
        main=c.main(w);exists=main and main['status']=='complete'
        self.loop('fire',1,fire*.65 if exists and c.fire['lit'] else 0.,pan,elapsed)
        batch=c.kitchen['batch']
        chef=next((a for a in w.agents if a.id==c.kitchen['chef']),None)
        heating=exists and batch and chef and h.inside(chef) and h.record(chef)['phase']=='cook'
        self.loop('simmer',2,pot*.38 if heating and batch['progress']>=6 else 0.,ppan,elapsed)
        self.loop('purr',3,pet*.18 if exists else 0.,0.,elapsed)
        # Camera/world geometry only: selecting a different resident has no role.
        indoor=False
        if app.camera.lens:
            center=app.camera.lens.forward((app.camera.x,app.camera.y));lens=app.camera.lens
            indoor=abs(center[0]-lens.cx)<8 and abs(center[1]-lens.cy)<7
        weather=c.weather
        landscape=0. if app.camera.overview else min(1.,max(.15,app.camera.zoom/44))
        self.loop('wind',4,weather.get('wind',0)*(.15 if indoor else .6)*landscape,0.,elapsed)
        # Search the visible world, then use the same spatial rule as living
        # sources. A pond must not snap on just because it enters a camera grid.
        camera=app.camera;view=app.viewport
        corners=[camera.unproject(p) for p in ((0,0),(view.width,0),(0,view.height),(view.width,view.height))]
        x0=max(0,int(min(p[0] for p in corners))-1);x1=min(w.size,int(max(p[0] for p in corners))+2)
        y0=max(0,int(min(p[1] for p in corners))-1);y1=min(w.size,int(max(p[1] for p in corners))+2)
        sources=(self.spatial(app,(x+.5,y+.5)) for y in range(y0,y1) for x in range(x0,x1) if w.tiles[y][x]=='water')
        water,wpan=max(sources,default=(0.,0.),key=lambda source:source[0]) if not camera.overview else (0.,0.)
        self.loop('water',5,water*(.025 if indoor else .12),wpan,elapsed)
        self.loop('rain',6,(.08 if indoor else .35)*landscape if weather.get('kind')=='rain' else 0.,0.,elapsed)
        current={a.id:(tuple(h.record(a)['pos']) if h.inside(a) else tuple(a.pos),h.inside(a),h.record(a)['phase'],h.record(a).get('meal_reserved',0)) for a in w.agents}
        changed_world=self.world_id!=id(w)
        if changed_world:self.previous=current;self.world_id=id(w);self.epoch=c.kitchen['epoch'];self.fire_used=c.fire['used']
        if not app.paused and not changed_world:
            moving=[]
            for a in w.agents:
                old=self.previous.get(a.id);state=current[a.id]
                if old is None:continue
                gain,stereo=self.spatial(app,state[0],state[1])
                if old[1]!=state[1]:self.effect('door-open' if state[1] else 'door-close',gain*.45,stereo,2.,'door')
                if old[0]!=state[0] and old[1]==state[1]:moving.append((gain,stereo,a,state))
                if state[3] and not old[3]:self.effect('dish',gain*.35,stereo,1.5,'table')
                if state[2]=='sleep' and old[2]!='sleep':self.effect('cloth-'+str(1+self.take%2),gain*.3,stereo,3.,'cloth')
            if moving:
                gain,stereo,a,state=max(moving,key=lambda item:item[0]);self.take+=1
                terrain='wood' if state[1] else 'snow' if c.snow_at(a.pos) else 'grass'
                self.effect('step-'+terrain+'-'+str(1+self.take%2),gain*.35,stereo,.65,'steps')
            if heating and batch['progress']<6:self.effect('chop',pot*.4,ppan,2.,'chop')
            if c.kitchen['epoch']!=self.epoch:self.effect('dish',pot*.4,ppan,1.5,'table')
            if c.fire['used']!=self.fire_used:self.effect('wood',fire*.4,pan,3.,'wood')
            if self.now>=self.next_pet and h.pets:
                kind='dog' if self.take%2 else 'cat'
                candidate=next((p for p in h.pets if p['kind']==kind and p['pose']!='walk'),None)
                if candidate:
                    gain,stereo=self.spatial(app,candidate['pos'],True)
                    self.effect(kind,gain*.3,stereo,35.,'pets')
                self.next_pet=self.now+42+(self.take%3)*11
        self.previous=current;self.epoch=c.kitchen['epoch'];self.fire_used=c.fire['used']

    def close(self):
        self.save()
        if self.enabled:
            for channel in self.channels:channel.stop()
