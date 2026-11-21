"""Utility extension for persistent construction goals; no rendering imports."""
from .pathfinding import astar
from .construction import BUILDING_SPECS as BLUEPRINTS


def score(candidate):
    p = candidate['parts']
    candidate['score'] = .35*p['N']+.25*p['G']+.20*p['P']+.20*p['C']-p['D']
    return candidate


def extend_candidates(world, a, options):
    village = world.village
    village.residents[str(a.id)]['current_tick'] = world.tick
    project = village.active(a.id)
    personality = .3+.7*a.personality['diligence']
    social_value = .3+.4*a.personality['cooperation']
    if project:
        missing = village.missing(a,project)
        for c in options:
            if c['kind']=='gather' and c.get('resource') in missing:
                c['parts'].update(N=.95,G=1,P=personality,C=social_value)
                c.update(project=project['id'],purpose=BLUEPRINTS[project['kind']]['name'],missing=missing[c['resource']])
                score(c)
        if not missing:
            path = astar(world,tuple(a.pos),tuple(project['work_pos']))
            if path is not None:
                options.append(score(dict(kind='build',project=project['id'],purpose=BLUEPRINTS[project['kind']]['name'],
                                          target=tuple(project['work_pos']),path=path,
                                          parts=dict(N=.95,G=1,P=personality,C=social_value,D=min(.12,len(path)*.004)))))
    else:
        desired = world.cabin.desired(world,a) if world.cabin else village.desired(a)
        if desired:
            options.append(score(dict(kind='plan_build',blueprint=desired,purpose=BLUEPRINTS[desired]['name'],target=a.pos,
                                      parts=dict(N=.95 if str(a.id) not in village.homes else .75,G=1,P=personality,C=social_value,D=.03))))
    if world.cabin:world.cabin.extend_candidates(world,a,options)
    return options


def choose(world, a, options):
    options = extend_candidates(world,a,options)
    urgent = a.needs['hunger'] >= 85 or a.needs['fatigue'] >= 90
    if urgent:
        desired = 'eat' if a.needs['hunger']>=85 and a.inventory['food'] else 'rest' if a.needs['fatigue']>=90 else 'gather'
        eligible = [c for c in options if c['kind']==desired and (desired!='gather' or c.get('resource')=='food')]
        best = max(eligible or options,key=lambda c:c['score'])
    else:
        best = max(options,key=lambda c:c['score'])
    if a.action:
        if not urgent or best['kind']==a.action['kind']:
            return
        # Long work is interruptible for basic needs. Old short actions retain
        # their existing hysteresis; the project itself is never abandoned.
        if a.action['kind'] not in ('build','plan_build','improve_cabin') and best['score'] < a.action['score']+.08:
            return
        if a.action['kind']=='build':
            world.village.pause(world,a,'食事または休息を優先')
    duration = {'build':32,'improve_cabin':32,'garden_pick':4,'plan_build':4,'gather':4,'rest':8}.get(best['kind'],2)
    if best['kind']=='go_hearth' and not world.hearth.reserve(a):
        return
    if best['kind'] != 'build':
        world.village.pause(world,a,'生活の作業を優先')
    a.action = dict(best,remaining=duration,age=0)
    a.reason = f"{best['kind']} S={best['score']:.3f} "+' '.join(f'{k}={v:.2f}' for k,v in best['parts'].items())
    world.log(a,'decision',a.reason,selected={k:v for k,v in best.items() if k!='path'},
              scores=[{k:v for k,v in c.items() if k!='path'} for c in options])
