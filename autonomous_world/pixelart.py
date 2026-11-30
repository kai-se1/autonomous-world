"""Original procedural pixel art. All drawing uses integer pixels, no AI RNG.

Cached source sprites are 32x32 terrain, 32x48 people, 16x16 icons.
Scaling always uses nearest-neighbour pygame.transform.scale.
"""
from functools import lru_cache
import pygame
from .presentation import appearance

INK = (67,55,53)
SKIN = (245,200,155)
SKIN_SHADE = (216,155,117)


def shade(c, amount):
    return tuple(max(0,min(255,v+amount)) for v in c[:3])


def surface(size):
    return pygame.Surface(size,pygame.SRCALPHA)


def rect(s,c,box):
    pygame.draw.rect(s,c,box)


def poly(s,c,points):
    pygame.draw.polygon(s,c,points)


@lru_cache(maxsize=8192)
def tile(kind='grass', variant=0, shore=0, frame=0):
    s = surface((32,32))
    grass = ((140,175,105),(143,177,107),(138,173,103),(145,179,109))
    base = grass[variant%4]
    s.fill(base)
    if kind == 'water':
        s.fill((92,160,171))
        rect(s,(99,167,176),(0,4+(frame%3)*2,32,2))
        for x,y in ((5,10),(21,24)):
            rect(s,(153,206,201),((x+frame*2)%26,y,5,1))
            rect(s,(70,142,159),((x+frame*2+2)%26,y+3,4,1))
        # N/E/S/W shoreline bits represent adjacent walkable ground.
        sand, edge = (205,193,134),(163,172,113)
        if shore & 1:
            rect(s,sand,(0,0,32,3)); rect(s,edge,(0,0,32,1)); rect(s,(159,199,182),(0,3,32,1))
        if shore & 2:
            rect(s,sand,(29,0,3,32)); rect(s,edge,(31,0,1,32))
        if shore & 4:
            rect(s,sand,(0,29,32,3)); rect(s,edge,(0,31,32,1))
        if shore & 8:
            rect(s,sand,(0,0,3,32)); rect(s,edge,(0,0,1,32))
        if shore and variant%3 == 0:
            rect(s,(91,135,80),(2,24,2,5)); rect(s,(117,154,86),(5,22,1,6))
            poly(s,(165,177,152),[(24,29),(26,27),(29,28),(30,30),(25,31)])
    else:
        if kind == 'rock' and variant == 5:
            rect(s,(162,173,120),(3,12,18,10))
            rect(s,(154,168,112),(0,16,28,6))
        # A few restrained grass strokes, never per-pixel random noise.
        if variant == 5:
            poly(s,(113,151,81),[(5,24),(4,20),(6,22),(8,18),(8,24)])
        if variant == 5:
            rect(s,(157,183,115),(22,10,4,1)); rect(s,(127,160,92),(24,9,1,2))
        if variant == 3 and kind == 'grass':
            rect(s,(100,143,77),(12,23,1,4))
            rect(s,(248,220,152),(11,21,3,3)); rect(s,(240,175,133),(12,22,1,1))
        if variant == 4 and kind == 'grass':
            for x,y in ((8,22),(21,12)):
                rect(s,(100,143,77),(x,y,1,5))
                rect(s,(251,240,204),(x-1,y-2,3,3))
                rect(s,(225,183,91),(x,y-1,1,1))
        if variant == 5 and kind != 'water':
            rect(s,(165,170,113),(10,24,9,2))
            rect(s,(177,177,122),(12,23,4,1))
            poly(s,(104,149,81),[(23,28),(21,23),(24,25),(26,21),(26,28)])
        if kind == 'rock' and variant == 5:
            poly(s,(151,154,131),[(5,24),(7,21),(11,21),(13,25),(5,26)])
            rect(s,(190,189,155),(7,22,3,1))
    return s


@lru_cache(maxsize=128)
def tree(variant=0, harvestable=False, faded=False):
    s = surface((40,60))
    pygame.draw.ellipse(s,(57,86,51,65),(3,48,34,9))
    rect(s,(94,69,48),(17,32,8,21))
    rect(s,(139,94,58),(18,32,5,20))
    rect(s,(174,121,69),(19,33,2,19))
    rect(s,(104,73,47),(22,43,1,6))
    rect(s,(121,84,49),(18,47,1,3))
    poly(s,(102,73,48),[(14,54),(18,48),(24,48),(28,54)])
    if variant%3 == 1:
        poly(s,(53,102,67),[(20,2),(34,23),(29,23),(39,40),(27,46),(7,43),(0,36),(10,23),(6,23)])
        poly(s,(77,128,75),[(20,4),(31,23),(25,22),(34,37),(24,40),(7,37),(14,21),(10,22)])
        poly(s,(110,152,84),[(20,8),(25,21),(17,18),(14,27),(10,29)])
    else:
        dark = (63,105,64) if variant%3 == 0 else (75,112,66)
        mid = (88,137,74) if variant%3 == 0 else (113,146,78)
        light = (125,166,87) if variant%3 == 0 else (147,169,92)
        poly(s,dark,[(9,12),(13,6),(28,6),(33,12),(36,13),(37,25),(40,30),(35,41),(27,44),(10,42),(3,37),(1,28),(5,20),(5,14)])
        poly(s,mid,[(8,14),(15,8),(27,9),(32,16),(32,23),(36,28),(31,37),(23,39),(8,35),(5,28),(9,22)])
        poly(s,light,[(11,15),(16,11),(26,12),(28,17),(22,18),(17,17),(12,23),(8,22)])
        rect(s,shade(mid,14),(24,28,6,3))
        rect(s,shade(dark,8),(10,33,5,2))
    if harvestable:
        # Golden tag by the base and a cut branch distinguish wood resources.
        rect(s,(93,65,42),(28,48,8,5)); rect(s,(214,173,105),(30,48,4,4))
        rect(s,(255,220,128),(14,47,3,3))
    if faded:
        s.set_alpha(140)
    return s


@lru_cache(maxsize=16)
def resource_sprite(kind, variant=0):
    s = surface((32,40))
    pygame.draw.ellipse(s,(64,85,51,60),(4,29,25,6))
    if kind == 'stump':
        rect(s,(109,76,48),(10,23,14,9))
        pygame.draw.ellipse(s,(203,162,99),(9,20,16,7))
        pygame.draw.ellipse(s,(151,108,65),(13,22,8,3),1)
    elif kind == 'food':
        poly(s,(63,112,65),[(4,28),(3,22),(7,16),(13,16),(16,13),(24,16),(29,23),(27,30)])
        poly(s,(91,145,74),[(6,23),(9,18),(14,20),(20,16),(25,20),(25,27),(8,28)])
        for x,y in ((8,22),(18,20),(23,25)):
            rect(s,(164,63,71),(x,y,4,4)); rect(s,(238,123,100),(x,y,2,1))
    else:
        poly(s,(89,103,99),[(4,30),(5,21),(11,14),(23,15),(29,24),(28,31),(17,34)])
        poly(s,(150,158,144),[(6,28),(7,22),(13,16),(22,17),(26,24),(21,30),(12,31)])
        poly(s,(193,195,172),[(8,22),(13,17),(22,18),(19,22)])
        pygame.draw.line(s,(108,126,119),(18,23),(20,28),1)
        rect(s,(244,215,137),(25,29,3,3))
    return s


def winter_details(s, agent_id, direction, y, mood, blink, sway):
    haru = agent_id == 0
    wool = (184, 75, 79) if haru else (61, 133, 154)
    trim = (247, 180, 122) if haru else (166, 224, 214)
    dark = shade(wool, -45)
    poly(s, dark, [(5, 10+y), (7, 4+y), (11, 2+y), (22, 2+y),
                   (26, 5+y), (28, 10+y), (26, 12+y), (6, 12+y)])
    poly(s, wool, [(7, 8+y), (9, 4+y), (13, 3+y), (22, 3+y),
                   (25, 6+y), (26, 9+y)])
    pygame.draw.circle(s, trim, (14 if haru else 20, 3+y), 2)
    rect(s, trim, (6, 9+y, 21, 2))
    for x in (9, 13, 17, 21, 25):
        rect(s, wool, (x, 10+y, 1, 2))
    # Two small locks under the brim, with Ao's longer bob at the sides.
    hair = appearance(agent_id).hair
    if direction != 'up':
        poly(s, hair, [(7, 11+y), (17, 11+y), (12, 14+y), (8, 15+y)])
        poly(s, shade(hair, 24), [(9, 11+y), (15, 11+y), (10, 13+y)])
        if not haru:
            rect(s, shade(hair, 28), (25, 13+y, 2, 6))

        shift = {'left': -2, 'right': 2}.get(direction, 0)
        iris = (103, 73, 48) if haru else (58, 87, 123)
        for x in (12+shift, 21+shift):
            if blink or mood == 'sleepy':
                pygame.draw.lines(s, INK, False, [(x-2, 17+y), (x, 18+y), (x+2, 17+y)])
            else:
                pygame.draw.ellipse(s, INK, (x-2, 14+y, 5, 6))
                rect(s, iris, (x-1, 17+y, 3, 2))
                rect(s, (255, 248, 224), (x-1, 15+y, 2, 2))
                if mood == 'hungry':
                    pygame.draw.line(s, hair, (x-2, 12+y), (x+1, 13+y))
        for x in (10+shift, 22+shift):
            pygame.draw.ellipse(s, (228, 137, 131), (x-2, 19+y, 4, 3))
        mouth = (143, 75, 73)
        if mood == 'happy':
            pygame.draw.ellipse(s, mouth, (15+shift, 20+y, 4, 3))
            rect(s, (243, 155, 145), (16+shift, 22+y, 2, 1))
        else:
            rect(s, mouth, (16+shift, 21+y, 2, 1))

    tail_x = 9 if direction == 'right' else 20
    poly(s, dark, [(tail_x, 26+y), (tail_x+5, 26+y),
                   (tail_x+5+sway, 34+y), (tail_x+sway, 34+y)])
    rect(s, wool, (tail_x+1, 27+y, 3, 5))
    rect(s, trim, (tail_x+1+sway, 32+y, 3, 1))
    pygame.draw.ellipse(s, dark, (8, 23+y, 18, 6))
    rect(s, wool, (9, 24+y, 16, 3))
    rect(s, trim, (10, 24+y, 13, 1))
    if direction != 'up':
        rect(s, (249, 216, 152), (16, 31+y, 2, 2))
        rect(s, (249, 216, 152), (16, 35+y, 2, 1))


@lru_cache(maxsize=4096)
def person(agent_id, active='idle', direction='down', frame=0, mood='normal', blink=None):
    s = surface((32,48))
    look = appearance(agent_id)
    hair, shirt = look.hair, look.shirt
    frame %= 4
    seated = active == 'rest'
    bob = (-1 if frame in (1,2) else 0) if active in ('idle','explore','rest') else (-1 if active == 'move' and frame%2 else 0)
    y = bob + (8 if seated else 0)
    # Soft ground shadow, shoes and small body.
    pygame.draw.ellipse(s,(52,66,49,65),(6,42,21,5))
    stride = (0,2,0,-2)[frame] if active == 'move' else 0
    if seated:
        rect(s,(68,74,81),(7,40,20,5)); rect(s,(99,76,57),(5,43,9,3)); rect(s,(99,76,57),(23,43,5,3))
    else:
        rect(s,(71,78,87),(11,36,5,8+max(0,stride)))
        rect(s,(83,88,94),(18,36,5,8-max(0,stride)))
        rect(s,(79,60,50),(10,43+min(0,stride),7,3))
        rect(s,(79,60,50),(18,43-max(0,stride),7,3))
    # Back hair silhouette: long hair / bob / ponytail remain distinct.
    if look.style == 'long':
        poly(s,shade(hair,-24),[(6,12+y),(25,10+y),(28,34+y),(22,36+y),(19,29+y),(8,34+y)])
    elif look.style == 'bob':
        rect(s,shade(hair,-25),(5,12+y,23,16))
    elif look.style == 'pony':
        poly(s,shade(hair,-15),[(24,7+y),(29,9+y),(31,23+y),(28,28+y),(25,23+y)])
        rect(s,look.accent,(25,11+y,4,3))
    # Torso, collar, seam, belt.
    poly(s,shade(shirt,-35),[(10,25+y),(22,25+y),(25,38+y),(9,38+y)])
    rect(s,shirt,(11,26+y,11,11))
    rect(s,shade(shirt,22),(12,27+y,3,8))
    rect(s,(239,220,174),(14,25+y,6,3))
    rect(s,shade(shirt,-15),(11,36+y,12,2))
    if look.style == 'work':
        rect(s,(68,88,104),(12,29+y,9,9))
        rect(s,(193,161,105),(12,26+y,2,8)); rect(s,(193,161,105),(20,26+y,2,8))
        rect(s,(150,171,175),(15,33+y,4,3))
    else:
        rect(s,look.accent,(20,30+y,2,2))
    arm = (0,-2,0,2)[frame] if active in ('move','gather','build','cook') else 0
    rect(s,shade(shirt,-12),(7,27+y+arm,4,7))
    rect(s,SKIN_SHADE,(7,33+y+arm,4,4))
    right_y = 28+y-arm
    if active == 'greet':
        right_y = 15+y+(frame%2)*3
    elif active in ('gather','eat','build','plan_build','cook'):
        right_y = 23+y+(frame%2)*3
    rect(s,shirt,(23,right_y,4,7))
    rect(s,SKIN,(23,right_y-2 if active == 'greet' else right_y+5,4,4))
    # Large original chibi head, stepped pixel silhouette and blush.
    poly(s,INK,[(10,4+y),(23,4+y),(27,9+y),(27,20+y),(23,25+y),(10,25+y),(6,20+y),(6,10+y)])
    poly(s,SKIN_SHADE,[(10,6+y),(23,6+y),(26,10+y),(26,20+y),(22,24+y),(11,24+y),(7,19+y),(7,11+y)])
    poly(s,SKIN,[(10,7+y),(22,7+y),(25,11+y),(25,19+y),(21,23+y),(11,22+y),(8,18+y),(8,11+y)])
    poly(s,hair,[(6,14+y),(6,9+y),(9,4+y),(15,2+y),(24,4+y),(27,9+y),(26,15+y),(22,11+y),(18,10+y),(13,13+y),(11,10+y),(9,16+y)])
    rect(s,shade(hair,25),(11,5+y,8,2)); rect(s,shade(hair,12),(8,8+y,4,2))
    if look.style == 'short' or look.style == 'work':
        poly(s,hair,[(9,5+y),(10,1+y),(14,4+y),(17,1+y),(22,5+y)])
    if look.style == 'bob':
        rect(s,hair,(6,12+y,4,11)); rect(s,hair,(24,12+y,3,11))
    if direction == 'up':
        poly(s,hair,[(7,11+y),(26,10+y),(26,20+y),(22,24+y),(11,23+y),(7,19+y)])
        rect(s,shade(hair,16),(11,12+y,3,7))
    elif agent_id not in (0, 1):
        side = -2 if direction == 'left' else 2 if direction == 'right' else 0
        eyes = (12+side,21+side)
        blink = active == 'idle' and frame == 3
        for ex in eyes:
            if mood == 'sleepy' or blink:
                rect(s,INK,(ex-1,17+y,3,1))
            elif mood == 'happy':
                poly(s,INK,[(ex-1,17+y),(ex,15+y),(ex+1,17+y)])
            else:
                rect(s,INK,(ex,15+y,2,3)); rect(s,(255,247,220),(ex,15+y,1,1))
            if mood == 'hungry':
                pygame.draw.line(s,shade(hair,-25),(ex-1,13+y),(ex+1,14+y),1)
        rect(s,(228,151,130),(10+side,19+y,3,1)); rect(s,(228,151,130),(22+side,19+y,2,1))
        if mood == 'happy':
            poly(s,(163,91,80),[(16+side,20+y),(19+side,20+y),(18+side,22+y),(17+side,22+y)])
        else:
            rect(s,(164,104,90),(17+side,21+y,2,1))
    # Individual accessories.
    if agent_id in (0, 1):
        winter_details(s, agent_id, direction, y, mood,
                       active == 'idle' and frame == 3 if blink is None else blink,
                       frame % 2 if active == 'move' else 0)
    elif agent_id%10 in (1,4,7,9):
        rect(s,look.accent,(24,11+y,4,3)); rect(s,(255,239,198),(25,11+y,1,1))
    if agent_id%10 == 3:
        rect(s,look.accent,(9,27+y,3,5))
    if active == 'cook':
        pygame.draw.line(s,(159,111,66),(24,29),(29,23+frame%2*4),2)
        pygame.draw.ellipse(s,(189,143,87),(27,22+frame%2*4,4,5))
    elif active == 'build':
        tx,ty = 25,20+(frame%2)*7
        pygame.draw.line(s,(127,83,48),(tx-2,ty+11),(tx+2,ty),3)
        rect(s,(83,95,99),(tx-2,ty,9,5)); rect(s,(193,198,176),(tx-1,ty,7,2))
        if frame==2:
            rect(s,(255,224,130),(29,36,2,2))
    elif active == 'plan_build':
        rect(s,(76,113,134),(17,29,13,10)); rect(s,(222,233,206),(19,31,8,1))
        rect(s,(222,233,206),(20,34,6,3)); rect(s,SKIN,(25,27+frame%2,3,3))
    elif active == 'gather':
        tx,ty = 27,23+(frame%2)*5
        pygame.draw.line(s,(115,77,46),(tx-4,ty+10),(tx,ty),2)
        poly(s,(198,203,181),[(tx-3,ty),(31,ty),(31,ty+5),(tx-2,ty+3)])
        if frame == 2:
            rect(s,(255,224,135),(29,35,2,2))
    elif active == 'eat':
        ax,ay = (22,20) if frame%2 else (24,28)
        rect(s,(179,68,63),(ax,ay+y,6,5)); rect(s,(236,115,86),(ax+1,ay+y,2,2))
        rect(s,(101,137,71),(ax+3,ay-2+y,3,2))
    elif active == 'explore':
        # Hand at brow; the head direction is selected by the view, not the AI.
        rect(s,SKIN,(23,13+y,6,3))
    return s


@lru_cache(maxsize=32)
def icon(kind):
    kind = {'doze':'rest','sleep':'rest','room_walk':'move','go_hearth':'greet','room_meal':'eat','improve_cabin':'build','garden_pick':'gather'}.get(kind,kind)
    s = surface((16,16))
    if kind == 'cook':
        rect(s,(91,98,87),(2,6,12,8));rect(s,(192,180,143),(3,5,10,2))
        rect(s,(205,183,133),(5,1,1,3));rect(s,(205,183,133),(10,0,1,3))
    elif kind == 'snug':
        poly(s,(192,106,85),[(2,4),(5,2),(8,5),(11,2),(14,4),(14,8),(8,14),(2,8)])
        rect(s,(246,193,141),(4,4,2,2))
    elif kind == 'build':
        pygame.draw.line(s,(126,85,48),(4,14),(10,3),3)
        rect(s,(79,93,97),(7,1,8,5)); rect(s,(200,205,183),(8,1,6,2))
    elif kind == 'plan_build':
        rect(s,(74,112,135),(1,2,14,12)); rect(s,(231,237,204),(4,5,8,1))
        pygame.draw.lines(s,(231,237,204),False,[(4,11),(4,8),(8,5),(12,8),(12,11)],1)
    elif kind == 'gather':
        pygame.draw.line(s,(110,76,48),(3,14),(10,3),2)
        poly(s,(87,99,100),[(8,2),(14,2),(15,7),(10,8),(7,4)])
        poly(s,(217,220,191),[(9,2),(14,2),(14,6),(11,6)])
    elif kind == 'eat':
        poly(s,(181,68,64),[(4,5),(7,4),(9,5),(12,4),(14,7),(13,12),(10,14),(7,13),(5,14),(2,10),(2,7)])
        rect(s,(239,129,100),(4,6,2,3)); rect(s,(103,80,44),(8,2,1,4))
        poly(s,(104,149,77),[(9,3),(11,1),(14,1),(12,4)])
    elif kind == 'rest':
        for x,y,k in ((1,9,4),(6,5,5),(10,1,5)):
            rect(s,(100,126,158),(x,y,k,1)); rect(s,(100,126,158),(x,y+k-1,k,1))
            pygame.draw.line(s,(100,126,158),(x+k-1,y),(x,y+k-1),1)
    elif kind == 'greet':
        rect(s,INK,(1,2,14,10)); rect(s,(255,242,203),(2,3,12,8))
        poly(s,INK,[(4,11),(4,15),(8,11)])
        for x in (4,7,10):
            rect(s,(103,139,103),(x,6,2,2))
    elif kind == 'explore':
        pygame.draw.circle(s,(128,94,61),(8,8),7)
        pygame.draw.circle(s,(251,230,180),(8,8),5)
        poly(s,(186,80,65),[(8,2),(6,9),(10,9)])
        poly(s,(94,130,147),[(8,14),(6,8),(10,8)])
        rect(s,INK,(8,7,1,2))
    elif kind == 'move':
        for x,y in ((3,7),(9,2)):
            rect(s,(127,91,58),(x,y+2,4,5)); rect(s,(164,123,76),(x+1,y,3,2))
    return s


class Art:
    """Bounded caches across the discrete zoom levels; no per-frame scaling."""
    def __init__(self):
        self.scaled = {}
        self.textures = {}

    def scale(self, key, source, zoom):
        cache_key = (key,zoom)
        if cache_key not in self.scaled:
            if len(self.scaled) > 10000:
                self.scaled.clear()
            size = (max(1,round(source.get_width()*zoom/32)),max(1,round(source.get_height()*zoom/32)))
            self.scaled[cache_key] = pygame.transform.scale(source,size)
        return self.scaled[cache_key]

    def ground(self, kind, variant, shore, frame, zoom):
        key = ('tile',kind,variant,shore,frame if kind == 'water' else 0)
        return self.scale(key,tile(*key[1:]),zoom)

    def resident(self, agent_id, active, direction, frame, mood, zoom):
        key = ('person',agent_id%10,active,direction,frame%4,mood)
        return self.scale(key,person(*key[1:]),zoom)

    def object(self, kind, variant, harvestable, faded, zoom):
        key = ('object',kind,variant,harvestable,faded)
        source = tree(variant,harvestable,faded) if kind == 'tree' else resource_sprite(kind,variant)
        return self.scale(key,source,zoom)

    def action_icon(self, kind, zoom):
        return self.scale(('icon',kind),icon(kind),max(24,zoom))
