"""Deterministic side-view life model. No pygame or wall-clock dependencies."""
from dataclasses import dataclass, field, asdict
from collections import deque
from pathlib import Path
import random,math,json,os

FORMAT='autonomous-world-sideview'
VERSION=1
DECORATIONS={
    'bookshelf':dict(name='本棚',wood=4,cell=(5,0)),
    'lamp':dict(name='ランプ',wood=2,cell=(6,0)),
    'plant':dict(name='鉢植え',wood=3,cell=(7,0)),
    'painting':dict(name='壁掛け絵画',wood=2,cell=(1,0),wall=True),
    'clock':dict(name='置時計',wood=3,cell=(3,0)),
    'chest':dict(name='収納箱',wood=4,cell=(4,0)),
    'candle':dict(name='キャンドル台',wood=2,cell=(0,5)),
    'weaving':dict(name='壁掛け織物',wood=3,cell=(0,3),wall=True),
}
MAX_ROOM_COMFORT=80
# Decorative anchors on the walkable shelves, ordered from west to east.
# They sit between resource nodes and leave the cabin and bridge approaches clear.
WINTER_FEATURES = (
    (10.5, 'reeds'), (13.75, 'boulder'), (20.5, 'snag'), (25, 'pond'),
    (34.5, 'drift'), (54, 'drift'), (55.75, 'boulder'),
    (66.5, 'pond'), (68.625, 'reeds'), (84, 'drift'),
    (86.25, 'boulder'), (89.5, 'snag'),
    (110, 'drift'), (119, 'snag'), (124.5, 'pond'), (126.75, 'reeds'),
    (139.5, 'boulder'), (155, 'drift'), (164, 'snag'), (174.5, 'pond'),
    (176.75, 'reeds'), (184.75, 'boulder'),
)
NAMES=('ハル','アオ')
LABELS={'wood':'木材','stone':'石材','food':'食料'}
def clock_hour(tick):return (16+tick/100)%24

@dataclass
class Resident:
    id:int
    place:dict
    personality:dict
    goal:str='小屋の増築'
    needs:dict=field(default_factory=lambda:dict(hunger=22.,fatigue=18.,social=25.,comfort=70.,health=100.))
    inventory:dict=field(default_factory=lambda:dict(food=2,wood=0,stone=0))
    action:dict|None=None
    reason:str=''
    decisions:list=field(default_factory=list)
    history:list=field(default_factory=list)
    committed:int=0
    wait:int=0
    facing:str='right'

class SideWorld:
    def __init__(self,seed=42):
        self.seed=seed;self.tick=0;self.rng=random.Random(seed);self.width=192
        self.heights=[]
        for x in range(self.width):
            y=14+round(2*math.sin(x*.085)+math.sin(x*.21))
            if self.heights:y=max(self.heights[-1]-1,min(self.heights[-1]+1,y))
            self.heights.append(y)
        # A gentle approach and a real walkable bridge over a deep ravine.
        deck=self.heights[91]
        for x in range(92,107):self.heights[x]=deck
        for x in range(107,115):self.heights[x]=deck+round((x-106)*(14-deck)/8)
        for x in range(65,80):self.heights[x]=14
        for x in range(60,65):self.heights[x]=self.heights[59]+round((x-59)*(14-self.heights[59])/6)
        for x in range(80,86):self.heights[x]=14+round((x-79)*(self.heights[86]-14)/7)
        # Enforce ramp edges for the entire navigable surface.
        for x in range(1,self.width):self.heights[x]=max(self.heights[x-1]-1,min(self.heights[x-1]+1,self.heights[x]))
        self.resources=[]
        for x in range(7,self.width-6,5):
            if 66<=x<=80 or 92<=x<=107:continue
            kind='food' if x%3==0 else 'wood' if x%3==1 else 'stone'
            self.resources.append(dict(x=x,kind=kind,amount=8,capacity=8))
        self.house=dict(id='cabin',name='こもれびの小屋',x=72,width=8,height=7,expanded=False)
        self.project=dict(paid=False,progress=0,total=120,complete=False,cost=dict(wood=8,stone=4))
        self.furniture=dict(complete=False,paid=False,progress=0,total=48,cost=dict(wood=4,stone=0))
        self.decorations=[]
        self.stock=dict(food=4,wood=0,stone=0);self.servings=0
        self.kitchen=dict(chef=None,paid=False,progress=0)
        self.fire=dict(lit=True,remaining=900,fuel=3)
        self.leases={};self.metrics=dict(harvested=0,meals=0,batches=0,entries=0,exits=0,built=0,crafted=0,greetings=0)
        self.events=[]
        self.agents=[Resident(i,dict(zone='outside',x=float(68+i*7)),{k:self.rng.random() for k in ('sociability','curiosity','diligence','cooperation','caution')}) for i in range(2)]
        self.pets=[dict(id=0,kind='dog',host=0,pose='walk',place=dict(zone='outside',x=67.)),
                   dict(id=1,kind='cat',host=1,pose='walk',place=dict(zone='outside',x=76.))]
    def hour(self):return clock_hour(self.tick)
    def night(self):return self.hour()>=22 or self.hour()<6
    def ground(self,x):
        x=max(0,min(self.width-1,int(x)))
        return 25 if 93<=x<=105 else self.heights[x]
    def surface(self,x):
        x=max(0,min(self.width-1,float(x)));i=int(x);t=x-i
        return self.heights[i]*(1-t)+self.heights[min(self.width-1,i+1)]*t
    def door(self):return self.house['x']+1
    def cells(self):
        return dict(door=(4,6),cook=(6,2),craft=(6,4),chair0=(3,3),chair1=(4,3),bed0=(1,4),bed1=(2,4),warm0=(2,2),warm1=(1,2),lounge0=(7,2),lounge1=(7,3))
    def blocked(self):return {(0,1),(1,1),(3,2),(4,2),(6,1),(7,1),(1,5),(2,5),(6,5)}|({(8,2)} if self.furniture['complete'] else set())
    def comfort(self):
        return min(MAX_ROOM_COMFORT,50+10*len(self.decorations))
    def place_decoration(self,kind):
        if kind not in DECORATIONS:return False,'家具が見つかりません'
        if kind in self.decorations:return False,'設置済みです'
        cost=DECORATIONS[kind]['wood']
        if self.stock['wood']<cost:return False,'木材が足りません'
        self.stock['wood']-=cost
        self.decorations.append(kind)
        return True,DECORATIONS[kind]['name']+'を壁際に設置しました'
    def inside(self,a):return a.place['zone']=='cabin'
    def occupied(self,exclude):return {tuple(a.place['cell']) for a in self.agents if a.id!=exclude and self.inside(a)}
    def route_room(self,start,goal,occupied=()):
        start,goal=tuple(start),tuple(goal);closed=self.blocked()|set(occupied)
        if goal in closed:return None
        queue=deque([start]);seen={start:None}
        while queue:
            p=queue.popleft()
            if p==goal:
                path=[]
                while seen[p] is not None:path.append(p);p=seen[p]
                return path[::-1]
            for q in ((p[0]-1,p[1]),(p[0]+1,p[1]),(p[0],p[1]-1),(p[0],p[1]+1)):
                if 0<=q[0]<self.house['width'] and 1<=q[1]<=6 and q not in closed and q not in seen:seen[q]=p;queue.append(q)
        return None
    def route_outside(self,start,end):
        start,end=round(start),int(end)
        if not (0<=start<self.width and 0<=end<self.width):return None
        step=1 if end>=start else -1
        path=list(range(start+step,end+step,step))
        return path if all(abs(self.surface(x)-self.surface(x-step))<=1 for x in path) else None
    def log(self,a,kind,message,**details):
        e=dict(tick=self.tick,agent=a.id,kind=kind,message=message,**details);self.events.append(e);self.events[:]=self.events[-500:]
        a.history.append(e.copy());a.history[:]=a.history[-30:]
    def action(self,a,kind,reason,**extra):
        a.action=dict(kind=kind,**extra);a.reason=reason;self.log(a,kind,reason)
    def choose(self,a):
        h,f=a.needs['hunger']/100,a.needs['fatigue']/100;p=a.personality
        night=self.night();costs=self.project['cost'] if not self.project['paid'] else self.furniture['cost']
        needed={k:max(0,v-self.stock[k]-a.inventory[k]) for k,v in costs.items()}
        if self.project['complete'] and self.furniture['complete']:
            remaining=[item['wood'] for kind,item in DECORATIONS.items() if kind not in self.decorations]
            if remaining:needed['wood']=max(needed.get('wood',0),min(remaining)-self.stock['wood']-a.inventory['wood'])
        if self.fire['fuel']<=1:needed['wood']=max(needed.get('wood',0),3-self.stock['wood']-a.inventory['wood'])
        choices=[]
        def add(kind,n,g,person,cost,reason,**data):
            score=.35*n+.25*g+.20*person+.20*(p['cooperation'] if kind in ('gather','build') else .3)-cost
            choices.append(dict(kind=kind,score=score,N=n,G=g,P=person,C=p['cooperation'] if kind in ('gather','build') else .3,D=cost,reason=reason,**data))
        add('home',max(h,f,.85 if night else .05),.8 if night else .05,p['caution'],.01 if night else .12,
            '夜になったので小屋で眠ろう' if night else 'お腹と疲れを整えるため、小屋でひと休みしよう',target=self.door())
        for kind in ('food','wood','stone'):
            need=max(0,6-self.stock['food'])/6 if kind=='food' else (1. if needed.get(kind,0)>0 else 0.)
            if kind!='food' and needed.get(kind,0)<=0:continue
            nodes=[(i,r) for i,r in enumerate(self.resources) if r['kind']==kind and r['amount']>0]
            if not nodes:continue
            i,r=min(nodes,key=lambda item:abs(item[1]['x']-a.place['x']))
            add('gather',max(h*.7 if kind=='food' else 0,need*.7),need,p['diligence'],min(.12,abs(r['x']-a.place['x'])*.003),
                ('食料を補充して、みんなの料理に使おう' if kind=='food' else '小屋の増築に使う' + LABELS[kind]+'を集めよう') if not self.project['complete'] else ('食料を補充しよう' if kind=='food' else ('暖炉の薪を補充しよう' if self.furniture['complete'] else '収納家具の材料を集めよう')),target=r['x'],resource=i)
        if not self.project['complete'] and (self.project['paid'] or all(self.stock[k]>=v for k,v in self.project['cost'].items())):
            add('build',.85,1,p['diligence'],0,'集めた資材で、小屋の増築を進めよう',target=self.house['x']+4)
        add('explore',.18,.25,p['curiosity'],.12,'まだ見ていない森や川辺を歩いてみよう',target=max(3,min(187,round(a.place['x'])+(12 if (self.tick//200+a.id)%2 else -12))))
        friend=next((b for b in self.agents if b.id!=a.id and not self.inside(b) and abs(b.place['x']-a.place['x'])<3),None)
        if friend:add('greet',a.needs['social']/100,.35,p['sociability'],0,'近くに仲間がいるから、少しお話ししよう',target=round(a.place['x']))
        choices.sort(key=lambda c:c['score'],reverse=True);a.decisions=choices
        choice=choices[0]
        if h>.80 or f>.85:choice=next(c for c in choices if c['kind']=='home')
        self.action(a,choice['kind'],choice['reason'],target=choice['target'],resource=choice.get('resource'),work=0)
        a.committed=self.tick+40
    def deposit(self,a):
        for key in self.stock:
            amount=max(0,a.inventory[key]-(1 if key=='food' else 0))
            a.inventory[key]-=amount;self.stock[key]+=amount
    def enter(self,a):
        cell=self.cells()['door']
        if cell in self.occupied(a.id):return False
        self.deposit(a);a.place=dict(zone='cabin',cell=list(cell));a.action=None;a.committed=self.tick+160
        self.metrics['entries']+=1;self.log(a,'enter','玄関から小屋へ入った');return True
    def release(self,a):
        self.leases={k:v for k,v in self.leases.items() if v!=a.id}
    def room_job(self,a,kind,key,reason):
        owner=self.leases.get(key)
        if owner is not None and owner!=a.id:return False
        self.release(a);self.leases[key]=a.id
        self.action(a,kind,reason,target=list(self.cells()[key]),lease=key,work=0)
        return True
    def indoor(self,a):
        if a.action is None:
            if a.needs['hunger']>40:
                if self.servings>0:
                    if self.room_job(a,'eat','chair'+str(a.id),'作った料理を食卓でいただこう'):return
                elif self.stock['food']>=2 and self.kitchen['chef'] in (None,a.id):
                    if self.room_job(a,'cook','cook','集めた食材で、ふたり分の料理を作ろう'):
                        self.kitchen['chef']=a.id;return
                elif a.needs['hunger']>78 and a.inventory['food']>0:
                    a.inventory['food']-=1;a.needs['hunger']=max(0,a.needs['hunger']-28);self.log(a,'eat','携帯食で空腹を落ち着けた')
                elif a.needs['hunger']>65:
                    self.room_job(a,'exit','door','食材を補充するため、森へ出かけよう');return
            if self.night() or a.needs['fatigue']>60:
                self.room_job(a,'sleep','bed'+str(a.id),'小屋のベッドで、朝までゆっくり眠ろう');return
            if not self.furniture['complete'] and self.project['complete'] and (self.furniture['paid'] or self.stock['wood']>=4):
                if self.room_job(a,'craft','craft','部屋で使う収納家具を作ろう'):return
            if self.tick>a.committed and 7<=self.hour()<21:
                self.room_job(a,'exit','door','ひと休みできたから、外の仕事へ戻ろう');return
            if self.decorations:
                self.room_job(a,'rest','lounge'+str(a.id),'家具のそばでゆっくりくつろごう')
            else:
                self.room_job(a,'rest','warm'+str(a.id),'暖炉のそばで、仲間とゆっくりくつろごう')
            return
        action=a.action;target=tuple(action['target']);pos=tuple(a.place['cell'])
        if pos!=target:
            if self.tick%3:return
            route=self.route_room(pos,target,self.occupied(a.id))
            if route:
                a.place['cell']=list(route[0]);a.wait=0
            else:
                a.wait+=1
                if a.wait>12:
                    occupied=self.occupied(a.id)
                    for cell in ((pos[0]+1,pos[1]),(pos[0]-1,pos[1]),(pos[0],pos[1]+1),(pos[0],pos[1]-1)):
                        if 0<=cell[0]<self.house['width'] and 1<=cell[1]<=6 and cell not in self.blocked()|occupied:
                            a.place['cell']=list(cell);a.wait=0;break
            return
        kind=action['kind'];action['work']+=1
        if kind=='exit':
            self.release(a);a.place=dict(zone='outside',x=float(self.door()));a.action=None
            a.committed=self.tick+80;self.metrics['exits']+=1;self.log(a,'exit','玄関から外へ出た');return
        if kind=='cook':
            k=self.kitchen
            if not k['paid']:
                if self.stock['food']<2:self.release(a);a.action=None;k['chef']=None;return
                self.stock['food']-=2;k['paid']=True;k['progress']=0
            k['progress']+=1
            if k['progress']>=32:
                self.servings+=2;self.metrics['batches']+=1;k.update(chef=None,paid=False,progress=0)
                self.log(a,'meal_ready','ふたり分の温かい料理ができた');self.release(a);a.action=None
        elif kind=='eat':
            if not action.get('paid'):
                if self.servings<=0:self.release(a);a.action=None;return
                self.servings-=1;action['paid']=True
            if action['work']>=20:
                a.needs['hunger']=max(0,a.needs['hunger']-55);self.metrics['meals']+=1;self.release(a);a.action=None
        elif kind=='craft':
            project=self.furniture
            if not project['paid']:
                if self.stock['wood']<4:self.release(a);a.action=None;return
                self.stock['wood']-=4;project['paid']=True
            project['progress']+=1
            if project['progress']>=project['total']:
                project['complete']=True;self.metrics['crafted']+=1;self.log(a,'crafted','収納家具を作って壁際へ置いた');self.release(a);a.action=None;a.goal='森の探索と暮らし'
        else:
            a.needs['fatigue']=max(0,a.needs['fatigue']-(.22 if kind=='sleep' else .10))
            a.needs['comfort']=min(100,a.needs['comfort']+.12+.04*len(self.decorations))
            other=any(b.id!=a.id and self.inside(b) for b in self.agents)
            if other:a.needs['social']=max(0,a.needs['social']-.10)
            if (a.needs['hunger']>65 or (kind=='sleep' and not self.night() and a.needs['fatigue']<25) or (kind=='rest' and self.tick>a.committed)):
                self.release(a);a.action=None
    def outdoor(self,a):
        self.deposit(a) if abs(a.place['x']-self.door())<.12 else None
        if a.action is None:self.choose(a)
        action=a.action
        if (a.needs['hunger']>88 or a.needs['fatigue']>92) and action['kind']!='home':
            self.action(a,'home','空腹や疲れが強くなったので、小屋へ戻ろう',target=self.door(),work=0);action=a.action
        target=action['target'];delta=target-a.place['x']
        if abs(delta)>.08:
            a.facing='right' if delta>0 else 'left'
            a.place['x']+=max(-.22,min(.22,delta));return
        a.place['x']=float(target);action['work']+=1;kind=action['kind']
        if kind=='home':self.enter(a)
        elif kind=='gather':
            resource=self.resources[action['resource']]
            if resource['amount']<=0:a.action=None;self.log(a,'failure','採集場所が空になったので、別の行動を選ぶ');return
            if action['work']%12==0:
                resource['amount']-=1;a.inventory[resource['kind']]+=1;self.metrics['harvested']+=1
                self.log(a,'harvest',LABELS[resource['kind']]+'を採集した')
                if action['work']>=36:
                    self.action(a,'home','採集した材料を小屋の共有収納へ運ぼう',target=self.door(),work=0)
        elif kind=='build':
            p=self.project
            if p['complete']:a.action=None;return
            if not p['paid']:
                if any(self.stock[k]<v for k,v in p['cost'].items()):a.action=None;return
                for k,v in p['cost'].items():self.stock[k]-=v
                p['paid']=True
            p['progress']+=1
            if p['progress']>=p['total']:
                p['progress']=p['total'];p['complete']=True;self.house.update(width=10,expanded=True)
                self.metrics['built']+=1;self.log(a,'built','小屋の増築が完成し、部屋が広くなった');a.action=None;a.goal='収納家具を作る'
        elif kind=='greet':
            if action['work']>=16:
                a.needs['social']=max(0,a.needs['social']-35);self.metrics['greetings']+=1;a.action=None;self.log(a,'greeting','近くの仲間と挨拶を交わした')
        elif action['work']>=16:a.action=None
    def step(self,count=1):
        for _ in range(count):
            self.tick+=1
            if self.tick%240==0:
                for r in self.resources:r['amount']=min(r['capacity'],r['amount']+1)
            if self.fire['remaining']>0:self.fire['remaining']-=1
            elif self.fire['fuel']>0:self.fire['fuel']-=1;self.fire['remaining']=900
            elif self.stock['wood']>0:self.stock['wood']-=1;self.fire['remaining']=900
            self.fire['lit']=self.fire['remaining']>0
            for a in self.agents:
                a.needs['hunger']=min(100,a.needs['hunger']+.025)
                a.needs['fatigue']=min(100,a.needs['fatigue']+(.012 if self.inside(a) else .025))
                a.needs['social']=min(100,a.needs['social']+.015)
                self.indoor(a) if self.inside(a) else self.outdoor(a)
            for pet in self.pets:
                host=self.agents[pet['host']];p=host.place
                if p['zone']=='outside':
                    pet['pose']='walk' if host.action and abs(host.action.get('target',p['x'])-p['x'])>.08 else 'curl';pet['place']=dict(zone='outside',x=max(0,p['x']-.7-pet['id']*.35))
                else:
                    action=host.action or {};settled=action.get('kind') in ('sleep','rest','eat') and tuple(p['cell'])==tuple(action.get('target',()))
                    pet['pose']='curl' if settled else 'walk'
                    pet['place']=dict(zone='cabin',cell=[p['cell'][0]+(.45 if pet['id'] else -.45),p['cell'][1]+.6])
    def state(self):
        return dict(format=FORMAT,version=VERSION,seed=self.seed,tick=self.tick,width=self.width,
                    heights=self.heights,resources=self.resources,house=self.house,project=self.project,furniture=self.furniture,decorations=self.decorations,
                    stock=self.stock,servings=self.servings,kitchen=self.kitchen,fire=self.fire,leases=self.leases,
                    metrics=self.metrics,events=self.events,agents=[asdict(a) for a in self.agents],pets=self.pets,rng=self.rng.getstate())
    def save(self,path):
        path=Path(path)
        if path.exists():
            old=json.loads(path.read_text(encoding='utf8'))
            if old.get('format')!=FORMAT:raise ValueError('旧形式のセーブには上書きしません')
        path.parent.mkdir(parents=True,exist_ok=True)
        temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(self.state(),ensure_ascii=False),encoding='utf8');os.replace(temporary,path)
    @classmethod
    def load(cls,path):
        data=json.loads(Path(path).read_text(encoding='utf8'))
        if data.get('format')!=FORMAT or data.get('version')!=VERSION:raise ValueError('旧版のセーブは横視点版と互換性がありません。旧版ランチャーで開いてください')
        world=cls(data['seed'])
        for key,value in data.items():
            if key not in ('format','version','agents','rng'):setattr(world,key,value)
        world.agents=[Resident(**a) for a in data['agents']]
        def tuples(v):return tuple(map(tuples,v)) if isinstance(v,list) else v
        world.rng.setstate(tuples(data['rng']));return world
