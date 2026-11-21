"""Deterministic shared-room life. No pygame or display state.

Outdoor coordinates remain at the doorway during an indoor stay. Indoor positions,
seat leases, warmth, pets and commitments are separately serialized.
"""
from copy import deepcopy
from collections import deque
from .pathfinding import astar

SEATS = tuple((x,y) for y in (5,7) for x in (8,9,10,11,12))
BEDS = tuple((x,y) for y in (12,14) for x in (6,8,10,12,14))
DOOR = (10,16)
BLOCKED = {(9,1),(10,1),(11,1),(9,2),(10,2),(11,2)}


def room_path(start, goal, occupied=()):
    start,goal = tuple(start),tuple(goal)
    blocked = BLOCKED | set(map(tuple,occupied))
    queue,seen = deque([start]),{start:None}
    while queue:
        pos=queue.popleft()
        if pos==goal:
            path=[]
            while seen[pos] is not None:
                path.append(list(pos));pos=seen[pos]
            return path[::-1]
        x,y=pos
        for nxt in ((x-1,y),(x,y-1),(x+1,y),(x,y+1)):
            if 1<=nxt[0]<=18 and 3<=nxt[1]<=16 and nxt not in blocked and nxt not in seen:
                seen[nxt]=pos;queue.append(nxt)
    return None


class Hearth:
    def __init__(self):
        self.house=None
        self.residents={}
        self.pets=[]
        self.entries=0
        self.pantry=0

    def state(self):
        return deepcopy(dict(house=self.house,residents=self.residents,pets=self.pets,entries=self.entries,pantry=self.pantry))

    @classmethod
    def restore(cls,data):
        result=cls()
        for key in ('house','residents','pets','entries'):
            setattr(result,key,deepcopy(data[key]))
        result.pantry=data.get('pantry',0)
        return result

    def hour(self,world):
        # One day is 2,400 fixed ticks (10 simulation minutes), initially 16:00.
        from .game_clock import hour
        return hour(world)

    def night(self,world):
        hour=self.hour(world)
        return hour>=22 or hour<6

    def record(self,a):
        return self.residents.setdefault(str(a.id),dict(inside=False,cold=0.,seat=None,
            pos=list(DOOR),previous=list(DOOR),phase='outside',entered=0,until=0,
            cooldown=0,wait=0,phase_since=0))

    def inside(self,a):
        return self.residents.get(str(a.id),{}).get('inside',False)

    def before_tick(self,world):
        if world.cabin:world.cabin.before_tick(world)
        if self.house is None and world.village:
            houses=[p for p in world.village.projects.values() if p['status']=='complete' and p['kind'] in ('house','large_house','cabin')
                    and (not world.cabin or str(p['id'])==world.cabin.roles.get('main'))]
            if houses:
                self.house=str(min(houses,key=lambda p:(p['completed'],int(p['id'])))['id'])
                self.pets=[dict(id=i,kind=kind,pos=[9.+i,10.],previous=[9.+i,10.],host=None,pose='curl')
                           for i,kind in enumerate(('dog','cat','cat'))]
                owner=next(a for a in world.agents if a.id==world.village.projects[self.house]['owner'])
                world.log(owner,'hearth','完成した山小屋で、全員が暮らし始めます' if world.cabin else '完成した家に、暖炉と寝床のある共有ラウンジを開きました')
        hour=self.hour(world)
        for a in world.agents:
            r=self.record(a)
            if not r['inside']:
                r['cold']=min(100,r['cold']+(.11 if hour>=18 or hour<7 else .015))
                if not a.action or a.action['kind']!='go_hearth':
                    r['seat']=None

    def available(self,a):
        leased={r['seat'] for key,r in self.residents.items() if key!=str(a.id) and r['seat'] is not None}
        return [i for i in range(len(SEATS)) if i not in leased]

    def candidate(self,world,a):
        r=self.record(a)
        if self.house is None or r['inside'] or world.tick<r['cooldown'] or not self.available(a):
            return None
        hour=self.hour(world)
        evening=hour>=18 or hour<6
        need=max(r['cold']/100,a.needs['fatigue']/100,(100-a.needs['comfort'])/100,a.needs['social']/100)
        if not evening and need<.55:
            return None
        target=tuple(world.village.projects[self.house]['work_pos'])
        path=astar(world,a.pos,target)
        if path is None:
            return None
        company=sum(self.inside(b) for b in world.agents)
        parts=dict(N=max(need,.98 if evening else 0),G=1. if evening or r['cold']>=55 or a.goal in ('comfort','social') else .4,
                   P=.55+.45*a.personality['sociability'],C=.8+min(.2,company*.04),D=min(.14,len(path)*.003))
        score=.35*parts['N']+.25*parts['G']+.20*parts['P']+.20*parts['C']-parts['D']
        return dict(kind='go_hearth',target=target,path=path,score=score,parts=parts,
                    evening=evening,cold=round(r['cold'],2),company=company,
                    motive='evening' if evening else 'cold' if r['cold']>=55 else 'fatigue' if a.needs['fatigue']>=55 else 'company' if a.needs['social']>=55 else 'comfort')

    def reserve(self,a):
        r=self.record(a)
        if r['seat'] is not None:
            return True
        free=self.available(a)
        if not free:
            return False
        neighbors=[SEATS[b['seat']] for b in self.residents.values() if b['inside'] and b['seat'] is not None]
        def distance(i):
            x,y=SEATS[i]
            return (min((abs(x-u)+abs(y-v) for u,v in neighbors),default=abs(x-10)+abs(y-4)),(i-a.id)%10)
        r['seat']=min(free,key=distance)
        return True

    def enter(self,world,a):
        if self.house is None or tuple(a.pos)!=tuple(world.village.projects[self.house]['work_pos']):
            return False
        r=self.record(a)
        if not self.reserve(a):
            return False
        if world.cabin:
            from .cabin_layout import DOOR as door
        else:door=DOOR
        if any(b['inside'] and tuple(b['pos'])==door for b in self.residents.values()):
            return False  # Door queue, not overlapping actors.
        r.update(inside=True,pos=list(door),previous=list(door),entered=world.tick,
                 until=world.tick+480+17*(a.id%10),phase='room_walk',phase_since=world.tick,wait=0)
        self.entries+=1
        if world.cabin:world.cabin.deposit(world,a)
        elif a.inventory['food']>=3:
            a.inventory['food']-=1;self.pantry+=1
            world.log(a,'hearth','持参した食料を1つ、みんなのおやつ箱に分けました')
        self.set_action(world,a,'room_walk','みんなのいる暖かい部屋に入り、自分の空いている場所へ向かう')
        world.log(a,'hearth','共有ラウンジへ帰ってきました')
        return True

    def set_action(self,world,a,kind,reason):
        r=self.record(a)
        r['phase'],r['phase_since']=kind,world.tick
        a.action=dict(kind=kind,remaining=max(1,r['until']-world.tick),age=0,score=1.,
                      parts=dict(N=1.,G=1.,P=a.personality['sociability'],C=1.,D=0.),reason_text=reason)
        a.reason=reason
        world.log(a,'hearth',reason)

    def leave(self,world,a,reason):
        r=self.record(a)
        r.update(inside=False,seat=None,phase='outside',cooldown=world.tick+240)
        a.action=None;a.next_decision=world.tick+1
        world.log(a,'hearth',reason)

    def step_resident(self,world,a):
        if world.cabin:
            return world.cabin.step_resident(world,a)
        r=self.record(a)
        r['previous']=r['pos'][:]
        if not r['inside']:
            return
        r['cold']=max(0,r['cold']-.4)
        a.needs['comfort']=min(100,a.needs['comfort']+.20)
        a.needs['social']=max(0,a.needs['social']-.22)
        a.needs['fatigue']=max(0,a.needs['fatigue']-.23)
        if a.needs['hunger']>=60 and (a.inventory['food']>0 or self.pantry>0):
            shared=a.inventory['food']<=0
            if a.inventory['food']>0:
                a.inventory['food']-=1
            else:
                self.pantry-=1
            a.needs['hunger']=max(0,a.needs['hunger']-45)
            world.metrics['eaten']+=1
            world.log(a,'hearth','おやつ箱の食料を1つ食べました' if shared else '持ってきた食料を、部屋でゆっくり食べました')
        # Basic needs can end a commitment; normal chores cannot.
        leaving=(a.needs['hunger']>=80 and not a.inventory['food']) or (world.tick>=r['until'] and not (self.hour(world)>=18 or self.hour(world)<7))
        target=DOOR if leaving else BEDS[r['seat']] if self.night(world) else SEATS[r['seat']]
        if tuple(r['pos'])!=target:
            if r['phase']!='room_walk':
                self.set_action(world,a,'room_walk','食料を補充しに外へ向かう' if leaving else '同じ寝室の、自分の布団へ移ろう' if self.night(world) else '暖炉のそばで、近くに座って休もう')
            if (world.tick+a.id)%3==0:
                occupied=[b['pos'] for key,b in self.residents.items() if key!=str(a.id) and b['inside']]
                path=room_path(r['pos'],target,occupied)
                if path:
                    r['pos']=path[0];r['wait']=0
                else:
                    # Replan around bodies, retaining the destination and seat.
                    r['wait']+=1
            return
        if leaving:
            self.leave(world,a,'お腹が空いたので、食料を補充しに出かけます' if a.needs['hunger']>=80 else '十分くつろいだので、外の仕事へ戻ります')
            return
        phase='sleep' if self.night(world) else 'doze' if self.hour(world)>=20+.35*(a.id%4) or (world.tick-r['entered']>=120 and a.needs['fatigue']>25) else 'snug'
        if r['phase']=='doze' and phase=='snug' and world.tick-r['phase_since']<180:
            phase='doze'
        if r['phase']!=phase:
            self.set_action(world,a,phase,{'sleep':'みんなと同じ寝室で、並べた布団に入って眠ろう。','doze':'暖かくて安心するから、ここで少しうたた寝しよう。','snug':'暖炉のそばで、みんなの近くに座ってしばらくくつろごう。'}[phase])
        if a.action:
            a.action['remaining']=max(1,r['until']-world.tick)

    def after_tick(self,world):
        settled=[a for a in world.agents if self.inside(a) and self.record(a)['phase'] in ('snug','doze','sleep')]
        rest_spots=[]
        for pet in self.pets:
            pet['previous']=pet['pos'][:]
            host=next((a for a in settled if a.id==pet['host']),None)
            if host is None and settled:
                host=min(settled,key=lambda a:(sum((self.record(a)['pos'][i]-pet['pos'][i])**2 for i in (0,1)),(a.id-pet['id'])%max(1,len(world.agents))))
                pet['host']=host.id
            if host:
                x,y=self.record(host)['pos']
                lap=pet['kind']=='cat' and pet['id']==1 and self.record(host)['phase']!='sleep'
                offsets={0:(.75,.70),1:(1.,-.40),2:(-.80,.45)}
                dx,dy=(.28,.18) if lap else offsets[pet['id']]
                target=(x+dx,y+dy)
                if pet['id']==2:
                    for ox,oy in ((dx,dy),(.8,.45),(-1.1,.6),(1.1,.6),(0.,1.1)):
                        candidate=(x+ox,y+oy)
                        if all(sum((candidate[i]-spot[i])**2 for i in (0,1))>=.49 for spot in rest_spots):
                            target=candidate
                            break
                rest_spots.append(target)
                dx,dy=target[0]-pet['pos'][0],target[1]-pet['pos'][1]
                distance=(dx*dx+dy*dy)**.5
                if distance>.09:
                    # A pet approaches on the floor before curling up at its host.
                    pet['pos']=[pet['pos'][0]+dx/distance*.09,pet['pos'][1]+dy/distance*.09]
                    pet['pose']='walk'
                else:
                    pet['pos']=list(target);pet['pose']='lap' if lap else 'curl'
            else:
                pet['host']=None;pet['pose']='curl'


def enable_hearth(world):
    from .construction import enable_building
    enable_building(world)
    if getattr(world,'hearth',None) is None:
        world.hearth=Hearth()
    return world
