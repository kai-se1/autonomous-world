"""Read-only Japanese presentation of existing Phase 1 state and events.

No pygame, world RNG, simulation mutation, or invented Phase 2 motives.
"""
from dataclasses import dataclass

LABEL = dict(food='食料', wood='木材', stone='石材', hunger='空腹', fatigue='疲労',
             health='体力', comfort='快適さ', social='交流欲求', exploration='探索欲求',
             collect='資源収集', explore='探索', rest='休息', eat='食事', greet='挨拶',
             gather='採集', move='移動', idle='待機', sociability='社交性', curiosity='好奇心',
             diligence='勤勉さ', cooperation='協調性', caution='慎重さ')
LABEL.update(build='建築',plan_build='建築計画')
LABEL.update(go_hearth='暖かい部屋へ帰宅',room_walk='室内をゆっくり移動',snug='寄り添ってくつろぐ',doze='うたた寝',sleep='布団で睡眠')
LABEL.update(cook='大鍋の料理',room_meal='食卓で食事',garden_pick='畑の収穫',improve_cabin='山小屋の改良')
NAMES = ('ハル', 'アオ', 'ヒナ', 'ユキ', 'モモ', 'ナギ', 'レン', 'ソラ', 'コハク', 'スミレ')


@dataclass(frozen=True)
class Appearance:
    hair: tuple
    shirt: tuple
    style: str
    accent: tuple


LOOKS = (
    Appearance((117,73,44),(103,146,77),'short',(245,205,98)),
    Appearance((44,42,51),(77,125,177),'bob',(234,177,137)),
    Appearance((231,185,87),(193,83,80),'pony',(128,67,64)),
    Appearance((202,211,216),(237,231,208),'short',(98,150,151)),
    Appearance((133,83,49),(225,182,77),'long',(251,230,169)),
    Appearance((46,44,47),(101,128,139),'work',(180,131,81)),
    Appearance((174,77,51),(151,104,74),'short',(231,181,91)),
    Appearance((75,117,163),(136,199,204),'bob',(245,222,170)),
    Appearance((222,181,92),(57,80,119),'short',(219,177,104)),
    Appearance((119,86,148),(187,159,203),'long',(223,194,222)),
)


def name(agent_id):
    return NAMES[agent_id] if 0 <= agent_id < len(NAMES) else f'住民{agent_id+1}'


def appearance(agent_id):
    return LOOKS[agent_id % len(LOOKS)]


def activity(agent):
    if not agent.action:
        return 'idle'
    return 'move' if agent.action.get('path') else agent.action['kind']


def expression(agent, active=None):
    active = active or activity(agent)
    if active in ('greet','snug'):
        return 'happy'
    if agent.needs['hunger'] >= 70:
        return 'hungry'
    if agent.needs['fatigue'] >= 70 or active in ('rest','doze','sleep'):
        return 'sleepy'
    if agent.needs['hunger'] < 25 and agent.needs['comfort'] >= 65:
        return 'happy'
    return 'normal'


def decision_for(agent):
    return next((e for e in reversed(agent.memory) if e['kind'] == 'decision'), None)


def selected_candidate(agent, event=None):
    event = event or decision_for(agent)
    if not event:
        return agent.action
    # Old version-1 logs identify the selected kind in the original message.
    kind = event['message'].split()[0]
    pool = [c for c in event.get('scores', []) if c['kind'] == kind]
    if agent.action and agent.action['kind'] == kind:
        return agent.action
    return recorded_choice(event, pool)


def recorded_choice(event, pool=None):
    if event.get('selected'):
        return event['selected']
    pool = pool if pool is not None else [c for c in event.get('scores',[]) if c['kind'] == event['message'].split()[0]]
    try:
        chosen_score = float(next(word[2:] for word in event['message'].split() if word.startswith('S=')))
    except (ValueError, StopIteration):
        return None
    # The old logger rounds S to three decimals. Do not guess between ties.
    matches = [c for c in pool if abs(c['score']-chosen_score) <= .000501]
    if len(matches) == 1:
        return matches[0]
    if matches:
        c = dict(matches[0])
        if len({v.get('resource') for v in matches}) > 1:
            c.pop('resource',None)
        c['ambiguous'] = True
        return c
    return None


def explain(agent, candidate=None, snapshot=None):
    """Use recorded utility components; historical needs only when captured.

    Old saves have no decision-time need snapshot. Their text deliberately uses
    the recorded components rather than attributing today's needs to yesterday.
    """
    c = candidate or (agent.action if agent.action and agent.action.get('reason_text') else selected_candidate(agent))
    if not c:
        return '次にすることを考えています。'
    kind, p = c['kind'], c.get('parts', {})
    n = p.get('N', 0)
    needs = snapshot.get('needs', {}) if snapshot else {}
    inventory = snapshot.get('inventory', {}) if snapshot else {}
    if kind=='gather' and c.get('cabin_supply'):
        return 'みんなの煮込みに使う'+('食料' if c['cabin_supply']=='food' else '薪')+'を持ち帰ろう。'
    if kind=='gather' and c.get('upgrade_supply'):
        return '山小屋の'+c['upgrade_supply']+'に必要な材料を集めよう。'
    if kind=='improve_cabin':return '家を増やさず、今の山小屋の'+c.get('purpose','居心地')+'を整えよう。'
    if kind=='garden_pick':return '山小屋のそばの畑から、料理に使う食料を収穫しよう。'
    if c.get('reason_text'):
        return c['reason_text']
    if kind=='go_hearth':
        return {'evening':'夕方になったから、みんなで使う暖かい部屋に帰ってゆっくりしよう。',
                'cold':'外で体が冷えたから、暖炉のある部屋で温まろう。',
                'fatigue':'疲れてきたから、暖かい部屋で座って休もう。',
                'company':'誰かの近くで過ごしたいから、共有ラウンジへ行こう。',
                'comfort':'居心地のよい部屋で、少し落ち着いて過ごそう。'}.get(c.get('motive'),'共有ラウンジで休もう。')
    if kind == 'build':
        return f"{c.get('purpose','計画中の建物')}を少しずつ建てよう。中断しても材料と進捗は保持できる。"
    if kind == 'plan_build':
        return f"{c.get('purpose','建物')}のため、資源や通路を避けて安全な場所を探そう。"
    if kind == 'gather' and c.get('project') and c.get('purpose'):
        return f"{c['purpose']}を建てる材料として、{LABEL.get(c.get('resource'),'資源')}を集めよう。"
    if kind == 'eat':
        base = 'お腹が空いてきたから、食事にしよう。' if n >= .4 else '持っている食料を食べて、空腹を和らげよう。'
    elif kind == 'rest':
        if needs:
            reasons = {'fatigue': needs['fatigue'], 'health': 100-needs['health'], 'comfort': (100-needs['comfort'])*.7}
            dominant = max(reasons, key=reasons.get)
            base = {'fatigue':'少し疲れたから、休憩しよう。', 'health':'体力を回復するために、ひと休みしよう。', 'comfort':'ゆっくり休んで、快適に過ごそう。'}[dominant]
        else:
            base = '休息で、疲れ・体力・快適さを整えよう。'
    elif kind == 'gather':
        resource = c.get('resource')
        if not resource:
            return '資源を集めよう。古い記録では資源の種類を特定できません。'
        if resource == 'food' and inventory.get('food', 100) < 2:
            base = '食料が少なくなったから、補充しよう。'
        elif resource == 'food' and needs.get('hunger', 0) >= 40:
            base = 'お腹が空いてきたから、食べ物を探そう。'
        else:
            base = f'{LABEL[resource]}を集めておこう。'
    elif kind == 'greet':
        base = '誰かと交流したいから、仲間に挨拶しよう。' if n >= .5 else '仲間に挨拶してみよう。'
    elif kind == 'explore':
        base = '訪問の記憶がない場所を探索しよう。'
    else:
        return '次の行動に向けて移動しよう。'
    # Explain only factors actually present in this selected candidate's score.
    factors = [(.25*p.get('G',0), '長期目標にも合っている。'),
               (.20*p.get('P',0), {'gather':'こつこつ集める性格にも合っている。', 'greet':'人と関わる性格にも合っている。', 'explore':'好奇心にも合っている。', 'eat':'慎重に暮らす性格にも合っている。', 'rest':'慎重に暮らす性格にも合っている。'}.get(kind,'')),
               (.20*p.get('C',0), '交流や協調の評価も後押ししている。')]
    strongest = max(factors, key=lambda f:f[0])
    if strongest[0] >= .12:
        base += strongest[1]
    return base


def short_speech(active, action=None):
    if active in ('snug','doze','sleep','go_hearth'):
        return {'snug':'ここ、あったかいね','doze':'ふぁ…ぬくぬく…','sleep':'おやすみなさい','go_hearth':'暖かい部屋に帰ろう'}[active]
    if active == 'build':
        return '少しずつ建てよう！'
    if active == 'plan_build':
        return '建てる場所を探そう'
    if active == 'gather':
        return LABEL.get((action or {}).get('resource'),'資源')+'を集めよう！'
    return {'eat':'いただきます！', 'rest':'ちょっと休もう', 'greet':'こんにちは！',
            'explore':'何があるかな？', 'move':'目的地へ向かおう'}.get(active, '')


def event_action(event):
    if event['kind']=='cabin':return 'cook'
    if event['kind']=='hearth':
        return 'snug'
    if event['kind']=='construction':
        return 'build'
    if event['kind'] == 'decision':
        return event['message'].split()[0]
    if event['kind'] == 'complete':
        return event['message'].split()[0]
    return 'failure'


def format_event(event):
    seconds = int(event['tick']*.25)
    stamp = f'{seconds//60:02d}:{seconds%60:02d}'
    who = name(event['agent'])
    if event['kind'] in ('construction','hearth','cabin'):
        return f'{stamp} — {who}：{event["message"]}'
    kind = event_action(event)
    verb = LABEL.get(kind, kind)
    if event['kind'] == 'decision':
        pool = [c for c in event.get('scores',[]) if c['kind'] == kind]
        choice = recorded_choice(event,pool) or {}
        if kind == 'greet' and 'partner' in choice:
            verb = name(choice['partner'])+'への挨拶'
        elif kind == 'gather':
            verb = LABEL.get(choice.get('resource'),'資源')+'の採集'
        message = f'{verb}を選択'
    elif event['kind'] == 'complete':
        message = f'{verb}を完了'
    else:
        message = '再計画：'+event['message']
    return f'{stamp} — {who}が{message}'


def filtered_events(world, resident=None, kind='all'):
    return [e for e in reversed(world.events)
            if (resident is None or e['agent'] == resident)
            and (kind == 'all' or event_action(e) == kind)]
