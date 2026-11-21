"""A bounded homestead and shared-pot life. No pygame, no extra RNG.

Old buildings and paid projects are retained in place. This policy controls NEW
plans; it never silently demolishes buildings, refunds materials or resets agents.
"""
from copy import deepcopy
from . import cabin_layout as layout
from .pathfinding import astar

KINDS={'main':'cabin','garden':'cabin_garden','woodshed':'woodshed','store':'cabin_store'}
IMPROVEMENTS={
    'insulation':dict(name='断熱',cost=dict(wood=4,stone=2),work=72),
    'storage':dict(name='収納',cost=dict(wood=5,stone=1),work=64),
    'furnishings':dict(name='家具の手入れ',cost=dict(wood=4,stone=1),work=64),
}


class Cabin:
    def __init__(self):
        self.anchor=[0,0]
        self.roles={}
        self.legacy=[]
        self.upgrades={key:0 for key in IMPROVEMENTS}
        self.improvement=None
        self.fire=dict(lit=False,remaining=0,used=0)
        self.weather=dict(kind='clear',wind=.3)
        self.garden=dict(stock=0,last_tick=0,grown=0)
        self.kitchen=dict(chef=None,batch=None,servings=0,fuel=0,epoch=0,batches=0,
                          raw_used=0,fuel_used=0,meals=0,last_tick=-1)

    def state(self):
        return deepcopy(self.__dict__)

    @classmethod
    def restore(cls,data):
        result=cls();result.__dict__.update(deepcopy(data));return result

    def main(self,world):
        return world.village.projects.get(str(self.roles.get('main')))

    def snow_at(self,pos):
        return max(abs(pos[0]-self.anchor[0]),abs(pos[1]-self.anchor[1]))>3

    def radius(self,origin,size):
        return all(max(abs(x-self.anchor[0]),abs(y-self.anchor[1]))<=8
                   for x in (origin[0],origin[0]+size[0]-1) for y in (origin[1],origin[1]+size[1]-1))

    def allowed(self,world,kind,origin):
        from .construction import BUILDING_SPECS as BLUEPRINTS
        role=next((r for r,k in KINDS.items() if k==kind),None)
        if role is None or role in self.roles:
            return False
        if role!='main' and (not self.main(world) or self.main(world)['status']!='complete'):
            return False
        return self.radius(origin,BLUEPRINTS[kind]['size'])

    def on_reserved(self,world,project):
        role=next(r for r,k in KINDS.items() if k==project['kind'])
        self.roles[role]=str(project['id'])
        if role=='main':
            self.anchor=[project['origin'][0]+2,project['origin'][1]+1]

    def desired(self,world,a):
        roles=('main','garden','woodshed','store')
        ids=[b.id for b in world.agents]
        if not ids:return None
        state=world.village.residents[str(a.id)]
        if world.tick<state['next_plan_tick']:return None
        for i,role in enumerate(roles):
            if role in self.roles:continue
            if role!='main' and (not self.main(world) or self.main(world)['status']!='complete'):return None
            return KINDS[role] if a.id==ids[i%len(ids)] else None
        return None

    def before_tick(self,world):
        h=world.hearth
        main=self.main(world)
        if main and main['status']=='complete' and h.house is None:
            # Hearth's ordinary opening code creates the pets and entry log.
            pass
        garden=world.village.projects.get(str(self.roles.get('garden')))
        if garden and garden['status']=='complete':
            elapsed=(world.tick-self.garden['last_tick'])//240
            if elapsed>0:
                gained=min(4-self.garden['stock'],elapsed)
                self.garden['stock']+=gained;self.garden['grown']+=gained
                self.garden['last_tick']=world.tick
        else:self.garden['last_tick']=world.tick
        k=self.kitchen
        if k['chef'] is not None:
            chef=next((a for a in world.agents if a.id==k['chef']),None)
            if chef is None or not h.inside(chef):k['chef']=None
        count=len(world.agents)
        if self.fire['lit']:
            self.fire['remaining']=max(0,self.fire['remaining']-1)
            if not self.fire['remaining']:self.fire['lit']=False
        if main and main['status']=='complete' and not self.fire['lit'] and k['fuel'] and any(h.inside(a) for a in world.agents):
            k['fuel']-=1;self.fire.update(lit=True,remaining=960,used=self.fire['used']+1)
            world.log(next(a for a in world.agents if h.inside(a)),'cabin','薪を暖炉にくべました')
        need=k['batch'] is not None or (k['servings']==0 and h.pantry>=count and k['fuel']>=1)
        if need and k['chef'] is None:
            people=[a for a in world.agents if h.inside(a) and not h.record(a).get('departing')
                    and not h.record(a).get('meal_reserved')
                    and (not h.night(world) or a.needs['hunger']>=60 or k['batch'])]
            if people:
                chef=max(people,key=lambda a:(a.personality['cooperation']+a.personality['diligence']-a.needs['fatigue']/200,-a.id))
                k['chef']=chef.id

    def deposit(self,world,a):
        h=world.hearth
        food=max(0,a.inventory['food']-1)
        fuel=min(1,a.inventory['wood'])
        a.inventory['food']-=food;h.pantry+=food
        a.inventory['wood']-=fuel;self.kitchen['fuel']+=fuel
        if food or fuel:
            world.log(a,'cabin',f'台所に食料{food}と薪{fuel}を持ち寄りました')

    def extend_candidates(self,world,a,options):
        from .building_ai import score
        h=world.hearth;k=self.kitchen
        for c in options:
            if c['kind']=='gather' and ((c.get('resource')=='food' and a.inventory['food']<3 and h.pantry+k['servings']<len(world.agents))
                or (c.get('resource')=='wood' and not a.inventory['wood'] and k['fuel']<2 and h.house is not None)):
                c['parts'].update(N=.95,G=1.,C=1.)
                c['cabin_supply']=c['resource'];score(c)
        garden=world.village.projects.get(str(self.roles.get('garden')))
        if garden and garden['status']=='complete' and self.garden['stock'] and a.inventory['food']<3:
            route=astar(world,a.pos,tuple(garden['work_pos']))
            if route is not None:
                options.append(score(dict(kind='garden_pick',target=garden['work_pos'],path=route,
                    parts=dict(N=.95,G=1.,P=a.personality['diligence'],C=1.,D=min(.15,len(route)*.004)))))
        p=self.improvement
        if p is None and all(r in self.roles and world.village.projects[self.roles[r]]['status']=='complete' for r in KINDS):
            builder=max(world.agents,key=lambda b:(b.personality['diligence'], -b.id))
            if a.id==builder.id:
                order=sorted(IMPROVEMENTS,key=lambda key:(self.upgrades[key],
                    -({'insulation':a.personality['caution'],'storage':a.personality['diligence'],'furnishings':a.personality['sociability']}[key])))
                key=next((key for key in order if self.upgrades[key]<3),None)
                if key:
                    self.improvement=p=dict(kind=key,owner=a.id,progress=0,total=IMPROVEMENTS[key]['work'],paid=False,receipt={},last_tick=-1)
        if p and p['owner']==a.id:
            cost=IMPROVEMENTS[p['kind']]['cost'];missing={key:n-a.inventory[key] for key,n in cost.items() if a.inventory[key]<n} if not p['paid'] else {}
            for c in options:
                if c['kind']=='gather' and c.get('resource') in missing:
                    c['parts'].update(N=.95,G=1.,C=.8)
                    c['upgrade_supply']=IMPROVEMENTS[p['kind']]['name'];score(c)
            if not missing:
                target=tuple(self.main(world)['work_pos']);route=astar(world,a.pos,target)
                if route is not None:
                    options.append(score(dict(kind='improve_cabin',target=target,path=route,
                        purpose=IMPROVEMENTS[p['kind']]['name'],parts=dict(N=.95,G=1.,P=a.personality['diligence'],C=.8,D=min(.1,len(route)*.003)))))
        return options

    def work_improvement(self,world,a):
        p=self.improvement
        if not p or p['owner']!=a.id or tuple(a.pos)!=tuple(self.main(world)['work_pos']):return False,'改良作業地点が無効です'
        if p['last_tick']==world.tick:return False,None
        if not p['paid']:
            cost=IMPROVEMENTS[p['kind']]['cost']
            if any(a.inventory[key]<n for key,n in cost.items()):return False,'改良材料が足りません'
            for key,n in cost.items():a.inventory[key]-=n
            p['paid']=True;p['receipt']=dict(cost)
        p['last_tick']=world.tick;p['progress']+=1
        if p['progress']>=p['total']:
            self.upgrades[p['kind']]+=1
            world.log(a,'cabin',IMPROVEMENTS[p['kind']]['name']+f'を改良しました（{self.upgrades[p["kind"]]}/3）')
            self.improvement=None
            return True,None
        return False,None

    def cook_tick(self,world,a):
        h=world.hearth;k=self.kitchen
        if k['chef']!=a.id or tuple(h.record(a)['pos'])!=layout.COOK:return
        if k['last_tick']==world.tick:return
        if k['batch'] is None:
            count=len(world.agents)
            if h.pantry<count or k['fuel']<1:
                k['chef']=None;return
            h.pantry-=count;k['fuel']-=1
            k['batch']=dict(portions=count,progress=0,total=32,raw_paid=count,fuel_paid=1)
            world.log(a,'cabin',f'食料{count}と薪1を使い、大鍋の煮込みを作り始めました')
        k['last_tick']=world.tick;k['batch']['progress']+=1
        if k['batch']['progress']>=k['batch']['total']:
            batch=k['batch'];k['servings']+=batch['portions'];k['raw_used']+=batch['raw_paid'];k['fuel_used']+=batch['fuel_paid']
            k['epoch']+=1;k['batches']+=1;k['batch']=None;k['chef']=None
            world.log(a,'cabin',f'全員分の煮込み{batch["portions"]}食ができました')

    def step_resident(self,world,a):
        h=world.hearth;r=h.record(a);k=self.kitchen
        r['previous']=r['pos'][:]
        r.setdefault('meal_reserved',0);r.setdefault('meal_remaining',0);r.setdefault('last_meal',-1);r.setdefault('last_meal_tick',-1000)
        r['cold']=max(0,r['cold']-(.4 if self.fire['lit'] else .04)-.05*self.upgrades['insulation'])
        if r['phase']=='sleep':a.needs['hunger']=max(0,a.needs['hunger']-.08)
        a.needs['comfort']=min(100,a.needs['comfort']+.20+.03*self.upgrades['furnishings'])
        a.needs['social']=max(0,a.needs['social']-.22);a.needs['fatigue']=max(0,a.needs['fatigue']-.23)
        if r['meal_reserved']:
            r['meal_remaining']-=1
            if r['meal_remaining']<=0:
                r['meal_reserved']=0;r['last_meal']=k['epoch'];r['last_meal_tick']=world.tick
                a.needs['hunger']=max(0,a.needs['hunger']-45);world.metrics['eaten']+=1;k['meals']+=1
                world.log(a,'cabin','共用の食卓で、ゆっくり食事を終えました')
            else:
                if r['phase']!='room_meal':h.set_action(world,a,'room_meal','同じ食卓で、みんなと一緒に食事をしよう。')
                return
        hungry=a.needs['hunger']>=35
        wants_meal=k['servings']>0 and world.tick-r['last_meal_tick']>=160 and (hungry or (h.hour(world)>=18 and a.needs['hunger']>=20 and r['last_meal']!=k['epoch'])) and (not h.night(world) or a.needs['hunger']>=60)
        emergency=a.needs['hunger']>=85 and not (a.inventory['food'] or h.pantry or k['servings'] or k['batch'])
        due=world.tick>=r['until'] and 7<=h.hour(world)<18
        if emergency or (due and k['chef']!=a.id and not wants_meal):r['departing']=True
        leaving=r.get('departing',False)
        chef=k['chef']==a.id and not leaving
        target=layout.DOOR if leaving else layout.COOK if chef else layout.SEATS[r['seat']] if wants_meal else layout.BEDS[r['seat']] if h.night(world) else layout.SEATS[r['seat']]
        if tuple(r['pos'])!=target:
            if r['phase']!='room_walk' or not a.action:
                h.set_action(world,a,'room_walk','食料を補充しに玄関へ向かう' if leaving else '大鍋の台所へ向かう' if chef else '共用の食卓へ向かう' if wants_meal else '壁際の自分の寝床へ向かう' if h.night(world) else 'みんなのいる暖炉と食卓のそばへ戻ろう')
            if (world.tick+a.id)%3==0:
                occupied=[b['pos'] for key,b in h.residents.items() if key!=str(a.id) and b['inside']]
                route=layout.path(r['pos'],target,occupied)
                if route:r['pos']=route[0];r['wait']=0
                else:r['wait']+=1
            return
        if leaving:
            h.leave(world,a,'食料補充や外の仕事へ。山小屋の場所と寝床はそのままです。')
            r['departing']=False
            if k['chef']==a.id:k['chef']=None
            return
        if chef:
            if r['phase']!='cook':h.set_action(world,a,'cook','同じ部屋の大鍋で、みんなの煮込みを作ろう。')
            self.cook_tick(world,a);return
        if wants_meal:
            k['servings']-=1;r['meal_reserved']=1;r['meal_remaining']=16
            h.set_action(world,a,'room_meal','同じ食卓で、みんなと一緒に煮込みを食べよう。');return
        if a.needs['hunger']>=75 and (a.inventory['food'] or (h.pantry and not k['batch'])):
            if a.inventory['food']:a.inventory['food']-=1
            else:h.pantry-=1
            r['meal_reserved']=1;r['meal_remaining']=16
            h.set_action(world,a,'room_meal','煮込みの材料が揃うまで、持ち寄った食料を食卓で食べよう。');return
        phase='sleep' if h.night(world) else 'doze' if h.hour(world)>=20+.35*(a.id%4) or (world.tick-r['entered']>=120 and a.needs['fatigue']>25) else 'snug'
        if r['phase']=='doze' and phase=='snug' and world.tick-r['phase_since']<180:phase='doze'
        if r['phase']!=phase or not a.action:
            h.set_action(world,a,phase,{'sleep':'同じ山小屋の壁際で、みんなと寝床を並べて眠ろう。','doze':'暖炉のそば、みんなの気配を感じながらうたた寝しよう。','snug':'食卓と暖炉を囲んで、近くに座ってしばらくくつろごう。'}[phase])


def enable_cabin(world):
    from .hearth import enable_hearth
    from .viewstate import resident_focus
    enable_hearth(world)
    if world.cabin is not None:return world
    cabin=world.cabin=Cabin();h=world.hearth
    x,y=resident_focus(world.agents,world.size);cabin.anchor=[int(x),int(y)]
    projects=world.village.projects
    candidates=[p for p in projects.values() if p['kind'] in ('house','large_house','cabin')]
    main=projects.get(str(h.house))
    if main is None and candidates:
        main=min(candidates,key=lambda p:(p['status']!='complete',not p['paid'],-p['progress'],abs(p['origin'][0]-x)+abs(p['origin'][1]-y),int(p['id'])))
    if main:
        cabin.roles['main']=str(main['id']);cabin.anchor=[main['origin'][0]+2,main['origin'][1]+1]
    for key,p in projects.items():
        if main and key==str(main['id']):continue
        role='garden' if p['kind'] in ('farm','cabin_garden') else 'store' if p['kind'] in ('warehouse','cabin_store') else 'woodshed' if p['kind']=='woodshed' else None
        from .construction import BUILDING_SPECS as BLUEPRINTS
        if role and role not in cabin.roles and cabin.radius(p['origin'],BLUEPRINTS[p['kind']]['size']):cabin.roles[role]=key
        else:
            cabin.legacy.append(key)
            if p['status']!='complete':p.update(policy_held=True,status='paused',pause_reason='山小屋拠点へ方針変更。材料と進捗を保管中')
    for a in world.agents:
        r=h.record(a)
        if r['inside']:
            index=r['seat']
            r['pos']=list(layout.BEDS[index] if r['phase']=='sleep' else layout.SEATS[index]);r['previous']=r['pos'][:]
        else:r['pos']=list(layout.DOOR);r['previous']=list(layout.DOOR)
        if a.action and (a.action['kind']=='plan_build' or (a.action['kind']=='build' and str(a.action.get('project')) in cabin.legacy)):
            a.action=None;a.next_decision=world.tick+1
    # Keep each pet and its host; only translate old indoor coordinates safely.
    for pet in h.pets:
        host=next((a for a in world.agents if a.id==pet['host'] and h.inside(a)),None)
        x,y=h.record(host)['pos'] if host else (8,9)
        dx,dy={0:(.75,.7),1:(.28,.18),2:(-.8,.45)}[pet['id']]
        pet['pos']=[x+dx,y+dy];pet['previous']=pet['pos'][:]
    if world.agents:world.log(world.agents[0],'cabin','小さな山小屋へ方針を移行。既存の建物・資材・工事進捗は保持しました')
    return world
