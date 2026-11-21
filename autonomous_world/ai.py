"""Feasible candidates and explainable utility decisions."""
from .pathfinding import astar


def candidates(world, a):
    n, p = a.needs, a.personality
    choices = []

    def add(kind, target, need, goal, personality, community, cost, **extra):
        parts = dict(N=need, G=float(a.goal == goal), P=personality, C=community, D=cost)
        score = .35*parts['N'] + .25*parts['G'] + .20*parts['P'] + .20*parts['C'] - cost
        choices.append(dict(kind=kind, target=target, score=score, parts=parts, **extra))

    if a.inventory['food']:
        add('eat', a.pos, n['hunger']/100, 'comfort', p['caution'], .1, 0)
    add('rest', a.pos, max(n['fatigue'], 100-n['health'], (100-n['comfort'])*.7)/100, 'comfort', p['caution'], .1, .02)
    for kind in ('food', 'wood', 'stone'):
        nearby = world.nearest_resources(a.pos, kind)
        for distance, key in nearby[:4]:
            target = tuple(map(int, key.split(',')))
            path = astar(world, a.pos, target)
            if path is not None:
                need = max(n['hunger']/100, .8 if a.inventory['food'] < 2 else .05) if kind == 'food' else .25/(1+a.inventory[kind]/5)
                add('gather', target, need, 'collect', p['diligence'], p['cooperation']*.5, min(.4, distance*.008), resource=kind, path=path)
                break
    others = sorted((b for b in world.agents if b.id != a.id and not (world.hearth and world.hearth.inside(b))), key=lambda b: (abs(b.pos[0]-a.pos[0])+abs(b.pos[1]-a.pos[1]), b.id))
    if others:
        b = others[0]
        path = astar(world, a.pos, b.pos)
        if path is not None:
            add('greet', b.pos, n['social']/100, 'social', p['sociability'], p['cooperation'], len(path)*.008, partner=b.id, path=path)
    targets = [(a.pos[0]+world.rng.randint(-12,12), a.pos[1]+world.rng.randint(-12,12)) for _ in range(4)]
    for target in targets:
        if world.walkable(target) and list(target) not in a.visited and target != a.pos:
            path = astar(world, a.pos, target)
            if path is not None:
                add('explore', target, n['exploration']/100, 'explore', p['curiosity'], .1, len(path)*.005, path=path)
                break
    return choices


def choose(world, a):
    urgent = a.needs['hunger'] >= 85 or a.needs['fatigue'] >= 90
    if a.action and not urgent:
        return
    options = candidates(world, a)
    if world.hearth:
        candidate = world.hearth.candidate(world,a)
        if candidate:
            options.append(candidate)
    if world.village is not None:
        from .building_ai import choose as choose_building
        return choose_building(world,a,options)
    if urgent:
        desired = 'eat' if a.needs['hunger'] >= 85 and a.inventory['food'] else 'rest' if a.needs['fatigue'] >= 90 else 'gather'
        restricted = [c for c in options if c['kind'] == desired and (desired != 'gather' or c.get('resource') == 'food')]
        best = max(restricted or options, key=lambda c: c['score'])
    else:
        best = max(options, key=lambda c: c['score'])
    # Commit to an ongoing action; emergency interruption also needs hysteresis.
    if a.action:
        if not urgent or best['kind'] == a.action['kind'] or best['score'] < a.action['score'] + .08:
            return
    a.action = dict(best, remaining=4 if best['kind'] == 'gather' else 8 if best['kind'] == 'rest' else 2, age=0)
    a.reason = f"{best['kind']} S={best['score']:.3f} " + ' '.join(f'{k}={v:.2f}' for k,v in best['parts'].items())
    world.log(a, 'decision', a.reason, scores=[{k:v for k,v in c.items() if k not in ('path',)} for c in options])
