"""Action execution. Harvests commit sequentially and atomically per tick."""
def fail(world, a, reason):
    if world.village is not None and a.action and a.action['kind']=='build':
        world.village.pause(world,a,reason)
    world.log(a, 'failure', reason)
    a.failures += 1
    world.metrics['failures'] += 1
    a.action = None
    a.next_decision = world.tick + 1


def execute(world, a):
    action = a.action
    if not action:
        return
    action['age'] += 1
    if action['age'] > 500:
        fail(world, a, '行動が時間切れになったため再計画')
        return
    path = action.get('path', [])
    if path:
        nxt = tuple(path[0])
        if not world.walkable(nxt) or abs(nxt[0]-a.pos[0])+abs(nxt[1]-a.pos[1]) != 1:
            fail(world, a, '移動経路が無効')
            return
        a.pos = nxt
        path.pop(0)
        a.visited.append(list(nxt))
        a.visited[:] = a.visited[-256:]
        return
    if action['kind']=='go_hearth':
        if world.hearth and world.hearth.enter(world,a):
            return
        # An occupied doorway is a queue; the timeout remains a recovery guard.
        return
    if action['kind']=='improve_cabin':
        done,error=world.cabin.work_improvement(world,a)
        if error:fail(world,a,error);return
        action['remaining']-=1
        if done or action['remaining']<=0:
            a.action=None;a.next_decision=world.tick+1
        return
    if action['kind'] == 'build':
        if world.village is None:
            fail(world,a,'建築計画がありません')
            return
        done,error = world.village.work(world,a,action['project'])
        if error:
            fail(world,a,error)
            return
        action['remaining'] -= 1
        if done or action['remaining'] <= 0:
            a.action = None
            a.next_decision = world.tick+1
        return
    action['remaining'] -= 1
    if action['remaining'] > 0:
        return
    kind = action['kind']
    if kind == 'plan_build':
        project = world.village.plan(world,a,action['blueprint']) if world.village else None
        if project is None:
            fail(world,a,'通路・資源・予約地を避けた建築場所が見つかりません')
            return
    elif kind == 'garden_pick':
        garden=world.village.projects.get(str(world.cabin.roles.get('garden')))
        if not garden or tuple(a.pos)!=tuple(garden['work_pos']) or world.cabin.garden['stock']<=0:
            fail(world,a,'畑の収穫待ちです');return
        world.cabin.garden['stock']-=1;a.inventory['food']+=1;world.metrics['harvested']+=1
    elif kind == 'gather':
        r = world.resources.get(f'{a.pos[0]},{a.pos[1]}')
        if not r or r['amount'] <= 0 or r['kind'] != action['resource']:
            fail(world, a, '資源が他の住民に採集されたため再計画')
            return
        r['amount'] -= 1
        a.inventory[r['kind']] += 1
        world.metrics['harvested'] += 1
    elif kind == 'eat':
        if a.inventory['food'] <= 0:
            fail(world, a, '食料がない')
            return
        a.inventory['food'] -= 1
        a.needs['hunger'] = max(0, a.needs['hunger']-45)
        world.metrics['eaten'] += 1
    elif kind == 'rest':
        a.needs['fatigue'] = max(0, a.needs['fatigue']-40)
        a.needs['health'] = min(100, a.needs['health']+15)
        a.needs['comfort'] = min(100, a.needs['comfort']+25)
    elif kind == 'explore':
        a.needs['exploration'] = max(0, a.needs['exploration']-45)
    elif kind == 'greet':
        b = next((b for b in world.agents if b.id == action['partner']), None)
        if b is None or (world.hearth and world.hearth.inside(b)) or abs(b.pos[0]-a.pos[0])+abs(b.pos[1]-a.pos[1]) > 2:
            fail(world, a, '挨拶相手が移動した')
            return
        for person in (a,b):
            person.needs['social'] = max(0, person.needs['social']-40)
        world.metrics['greetings'] += 1
    world.log(a, 'complete', f'{kind} 完了')
    a.action = None
    a.next_decision = world.tick + 1
