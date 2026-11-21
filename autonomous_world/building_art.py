"""Original cached construction sprites, separate from collision footprints."""
from functools import lru_cache
import pygame
from .construction import BUILDING_SPECS as BLUEPRINTS


@lru_cache(maxsize=320)
def _construction_structure(kind, stage, owner=0):
    width,height = BLUEPRINTS[kind]['size']
    w,h = width*32,height*32
    s = pygame.Surface((w+12,h+32),pygame.SRCALPHA)
    def box(c,r): pygame.draw.rect(s,c,r)
    def line(c,a,b,n=2): pygame.draw.line(s,c,a,b,n)
    dark,wood = (98,74,52),(171,126,75)
    # Footprint is at x=6,y=28. The roof rises above it, not a new obstacle.
    pygame.draw.ellipse(s,(63,76,46,65),(3,h+17,w+6,12))
    if stage == 0:
        for x in range(7,w+5,10):
            box((238,204,118),(x,29,5,2)); box((238,204,118),(x,h+25,5,2))
        for y in range(31,h+24,10):
            box((238,204,118),(6,y,2,5)); box((238,204,118),(w+3,y,2,5))
        for x,y in ((8,32),(w+1,32),(8,h+24),(w+1,h+24)):
            box(dark,(x-1,y-8,4,11)); box(wood,(x,y-8,2,10))
        box((226,207,153),(w//2-4,h+11,19,12))
        line(dark,(w//2,h+14),(w//2+10,h+14),1)
        return s
    # Foundations/landscaping, visible well before completion.
    box((123,129,113),(7,31,w-2,h-5))
    box((183,176,142),(9,33,w-6,h-9))
    if kind in ('road','plaza','farm'):
        base = (169,137,87) if kind=='farm' else (189,181,143)
        box(base,(8,32,w-4,h-7))
        if kind in ('road','plaza'):
            for yy in range(36,h+22,12):
                for xx in range(12,w,16):
                    box((205,197,158),(xx+(4 if yy%24 else 0),yy,10,7))
        else:
            # Empty farm site: no seeds, crops, water or farming animation yet.
            box((186,157,106),(18,43,w-25,h-29))
        if stage >= 2 and kind != 'road':
            for xx in range(11,w+1,24):
                box(dark,(xx,29,3,9)); box(wood,(xx,29,2,6))
            line(wood,(11,34),(w-1,34),2)
            if kind=='plaza' and stage==4:
                pygame.draw.circle(s,(164,155,119),(w//2+6,h//2+26),10,2)
        if stage < 4:
            line(wood,(18,h+12),(39,h-3),3)
        return s
    if stage == 1:
        for xx in range(12,w-3,16):
            box((206,195,156),(xx,h+17,12,6))
        return s
    wall_top, wall_bottom = 54,h+24
    for xx in (13,w-4):
        box(dark,(xx,wall_top,5,wall_bottom-wall_top))
        box(wood,(xx+1,wall_top,3,wall_bottom-wall_top))
    line(wood,(14,60),(w-3,60),4)
    if stage == 2:
        line(wood,(15,wall_bottom-3),(w-3,61),3)
        line(wood,(15,61),(w-3,wall_bottom-3),3)
        return s
    box((224,196,143),(13,65,w-16,wall_bottom-65))
    box((195,159,108),(w-17,65,14,wall_bottom-65))
    for yy in range(73,wall_bottom-3,10):
        line((208,177,123),(14,yy),(w-19,yy),1)
    for xx in (14,w-19):
        box(wood,(xx,65,4,wall_bottom-65))
    roof_colors = ((162,85,65),(126,123,87),(90,127,128))
    roof = (104,121,126) if kind=='warehouse' else roof_colors[owner%3]
    roof_poly = [(4,66),(w//2+6,8),(w+8,66),(w+8,77),(4,77)]
    pygame.draw.polygon(s,dark,roof_poly)
    pygame.draw.polygon(s,roof,[(8,65),(w//2+6,13),(w+4,65),(w+4,72),(8,72)])
    for yy in range(34,70,9):
        inset = max(0,(66-yy)//2)
        line(tuple(min(255,c+22) for c in roof),(10+inset,yy),(w+1-inset,yy),2)
    if stage == 3:
        # One side remains an exposed timber frame until the project is done.
        pygame.draw.polygon(s,(166,139,87),[(w//2+6,13),(w+4,65),(w//2+6,65)])
        for yy in (36,53,67):
            line(dark,(w//2+6,yy),(w+1-(66-yy)//2,yy),2)
    else:
        door_w = 27 if kind=='warehouse' else 17
        door_x = w//2+6-door_w//2
        box(dark,(door_x-2,wall_bottom-29,door_w+4,30))
        box((139,96,57),(door_x,wall_bottom-27,door_w,27))
        box((232,194,105),(door_x+door_w-5,wall_bottom-14,2,2))
        for xx in (23,w-34):
            if abs(xx-door_x)>12:
                box(dark,(xx,82,15,16)); box((153,189,184),(xx+2,84,11,12))
                line((240,221,164),(xx+7,84),(xx+7,95),1)
        if kind=='warehouse':
            box((191,153,91),(w//2-8,77,27,12))
            box(dark,(w//2-3,80,15,6)); line((235,211,152),(w//2+4,80),(w//2+4,86),1)
        else:
            box((109,83,63),(w-25,12,10,30)); box((151,118,84),(w-24,11,8,4))
    return s


def stage_for(project):
    if project['status']=='complete':
        return 4
    if not project['paid']:
        return 0
    return 1 if project['progress']/project['total']<.25 else 2 if project['progress']/project['total']<.55 else 3

@lru_cache(maxsize=320)
def structure(kind,stage,owner=0):
    """Permanent cutaway: a roof is never an opaque cover, at any zoom."""
    if stage<3:return _construction_structure(kind,stage,owner)
    w,h=(n*32 for n in BLUEPRINTS[kind]['size'])
    if kind in ('farm','plaza','road'):
        return _construction_structure(kind,stage,owner)
    s=pygame.Surface((w+12,h+32),pygame.SRCALPHA)
    pygame.draw.rect(s,(172,128,82),(6,28,w,h))
    if kind=='cabin_garden':
        pygame.draw.rect(s,(129,96,66),(8,30,w-4,h-4))
        for y in range(36,h+20,12):pygame.draw.line(s,(176,128,75),(12,y),(w,y),3)
        return s
    for y in range(34,h+25,12):pygame.draw.line(s,(151,105,68),(7,y),(w+3,y))
    for r in ((6,28,w,5),(6,28,5,h),(w+1,28,5,h),(6,h+23,w//2-8,5),(w//2+20,h+23,w//2-14,5)):
        if r[2]>0:pygame.draw.rect(s,(101,75,53),r)
    roof=pygame.Surface(s.get_size(),pygame.SRCALPHA)
    pygame.draw.polygon(roof,(127,99,87,14),[(3,30),(w//2+6,19),(w+8,30),(w+8,h+24),(3,h+24)])
    pygame.draw.line(roof,(239,239,222,14),(8,30),(w+3,30),3)
    for x in range(14,w,16):pygame.draw.line(roof,(95,79,72,14),(x,30),(x,h+23))
    s.blit(roof,(0,0))
    if stage==3:pygame.draw.line(s,(217,171,85),(8,33),(w+2,h+21),2)
    return s
