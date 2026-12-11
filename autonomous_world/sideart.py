"""Original layered pixel art, side-view camera and roofless isometric interior."""
from functools import lru_cache
import math
import pygame
from .sideworld import DECORATIONS, WINTER_FEATURES
from .landscape_art import earth_tile, ravine_water, shade, snow_bank, tree, tributary, winter_feature
from .pixelart import person
from .room_art import room_backdrop
from .hearth_view import pet_art,sleeper
from .cabin_view import resident as meal_sprite
from .valley_atmosphere import ridge_surface, window_light
from .side_lighting import (chimney_smoke, mix, shadow, sky_image,
                            tinted_sprite, warm_light, winter_particles)

SKY=(133,191,206);INK=(52,48,49);CREAM=(248,237,205);WOOD=(114,78,54)
def rect(s,c,b):pygame.draw.rect(s,c,tuple(round(v) for v in b))
def line(s,c,a,b,w=1):pygame.draw.line(s,c,tuple(map(round,a)),tuple(map(round,b)),w)
def poly(s,c,p):pygame.draw.polygon(s,c,[tuple(map(round,q)) for q in p])
@lru_cache(maxsize=1024)
def scale(s,z):return pygame.transform.scale(s,(max(1,round(s.get_width()*z)),max(1,round(s.get_height()*z))))

@lru_cache(maxsize=4)
def cloud(kind):
    s=pygame.Surface((118,46),pygame.SRCALPHA)
    for color,offset in (((159,181,188),5),((210,222,217),2),((243,239,219),0)):
        for x,y,w,h in ((8,24,99,13),(25,13,65,22),(43,3,32,28),(14,20,28,17),(74,18,30,18)):
            rect(s,color,(x,y+offset,w,h))
    rect(s,(255,248,226),(46,5,22,5));rect(s,(255,248,226),(28,15,20,4))
    return s

@lru_cache(maxsize=8)
def house_art(expanded,night,frame=0):
    w=140 if expanded else 112
    s=pygame.Surface((w+20,106),pygame.SRCALPHA)
    rect(s,(67,58,51),(10,92,w,12))
    for y in range(94,104,5):
        for x in range(12,w+8,13):rect(s,(139,133,111),(x+(y%2)*4,y,10,3))
    rect(s,(94,64,45),(14,40,w-8,53))
    for y in range(46,92,7):
        rect(s,(163,115,66),(16,y,w-12,5));line(s,(199,151,88),(18,y),(w,y))
        for x in range(24,w,27):rect(s,(122,82,51),(x+(y%3)*3,y+2,3,2))
    for x in (15,w+1):rect(s,(75,56,44),(x,42,5,51))
    poly(s,(53,55,49),[(0,48),(28,9),(w-7,9),(w+19,48)])
    poly(s,(88,105,83),[(4,44),(29,12),(w-8,12),(w+14,44)])
    for y in range(16,45,6):
        inset=(45-y)*.72;line(s,(124,137,99),(inset+4,y),(w+14-inset,y),3)
        for x in range(28,w,19):rect(s,(73,88,74),(x+(y%3)*2,y+2,9,1))
    # A broken snow cap follows the pitch instead of floating above the roof.
    poly(s,(114,145,150),[(11,37),(29,12),(w-8,12),(w+7,32),(w-1,31),
                           (w-11,23),(w-31,22),(w-40,19),(39,20),(27,23),(17,37)])
    poly(s,(203,223,218),[(16,34),(29,11),(w-8,11),(w+5,29),(w-1,28),
                           (w-13,20),(w-29,18),(w-40,16),(35,17),(26,20)])
    for x,y,length in ((26,22,5),(w-19,20,4),(w-7,25,6)):
        line(s,(232,240,231),(x,y),(x+length,y))
    rect(s,(90,82,70),(w-28,0,11,27));rect(s,(154,142,114),(w-30,0,15,4))
    rect(s,(63,48,42),(51,59,23,35));rect(s,(119,82,51),(54,61,17,31))
    rect(s,(190,158,89),(67,77,2,2))
    for x in (23,82):
        rect(s,(68,52,43),(x,56,21,23))
        rect(s,(242,195,103) if night else (135,178,177),(x+2,58,17,18))
        rect(s,(255,223,137) if night else (193,212,186),(x+3,59,6,7))
        line(s,(110,78,48),(x+10,58),(x+10,77),2);line(s,(110,78,48),(x+2,67),(x+19,67),2)
        rect(s,(73,92,56),(x-2,79,25,4))
    if expanded:
        rect(s,(77,57,43),(112,62,22,27));rect(s,(182,143,83),(114,64,18,23))
    rect(s,(184,156,108),(48,94,30,3));rect(s,(116,97,72),(45,98,36,3))
    # Herbs at the doorway and a discreet lamp, independent from collision.
    for x in (42,w-9):
        rect(s,(131,84,57),(x,84,7,8));line(s,(67,107,60),(x+3,84),(x+3,74),2)
        rect(s,(129,157,76),(x,76,7,3))
    return s

@lru_cache(maxsize=len(DECORATIONS))
def decoration_art(kind):
    surface=pygame.Surface((30,40),pygame.SRCALPHA)
    if kind=='bookshelf':
        rect(surface,(104,69,47),(3,4,24,33))
        rect(surface,(65,47,39),(6,6,18,27))
        for y, books in (
            (14, ((7,6,3,(144,79,63)), (10,7,4,(100,130,111)), (15,5,3,(184,149,91)))),
            (23, ((8,5,5,(126,118,151)), (14,7,3,(143,89,65)), (17,6,4,(85,117,126)))),
            (32, ((7,4,7,(112,122,83)), (16,7,4,(176,128,87)))),
        ):
            for x,height,width,color in books:
                rect(surface,color,(x,y-height,width,height))
                line(surface,shade(color,32),(x,y-height+1),(x+width-2,y-height+1))
                rect(surface,shade(color,-25),(x+width-1,y-height,1,height))
            rect(surface,(145,95,61),(5,y,20,2))
            line(surface,(184,133,82),(5,y),(24,y))
        line(surface,(174,117,72),(4,6),(4,34))
        line(surface,(135,88,56),(25,8),(25,33))
        rect(surface,(151,100,62),(3,34,24,2))
    elif kind=='lamp':
        pygame.draw.ellipse(surface,(79,65,48),(7,33,16,5))
        pygame.draw.ellipse(surface,(155,120,66),(8,33,14,3))
        rect(surface,(96,74,49),(13,17,4,17))
        line(surface,(198,155,83),(14,19),(14,33))
        poly(surface,(115,85,57),[(7,6),(23,6),(28,18),(26,20),(4,20),(2,18)])
        poly(surface,(217,172,104),[(8,7),(22,7),(26,17),(4,17)])
        poly(surface,(243,204,137),[(10,7),(15,7),(16,17),(7,17)])
        poly(surface,(177,131,79),[(19,7),(22,7),(26,17),(22,17)])
        line(surface,(250,216,151),(5,18),(25,18))
        rect(surface,(162,124,72),(14,4,3,2))
    elif kind=='plant':
        poly(surface,(152,84,58),[(7,28),(23,28),(20,37),(10,37)])
        poly(surface,(186,111,76),[(9,29),(15,29),(16,36),(11,36)])
        pygame.draw.ellipse(surface,(205,133,91),(6,25,18,6))
        pygame.draw.ellipse(surface,(75,53,41),(8,26,14,3))
        for tip,leaf,color in (
            ((5,15), [(2,12),(9,12),(13,17),(12,21),(6,19)], (88,123,74)),
            ((17,7), [(16,4),(21,7),(21,12),(16,17),(13,12)], (83,128,83)),
            ((25,16), [(28,13),(27,19),(23,23),(18,22),(21,17)], (105,143,86)),
            ((9,23), [(4,20),(10,20),(15,25),(11,26)], (65,104,76)),
        ):
            poly(surface,color,leaf)
            line(surface,shade(color,27),(15,27),tip)
    elif kind=='painting':
        rect(surface,(76,51,37),(1,13,28,23))
        rect(surface,(160,107,66),(2,14,26,21))
        line(surface,(210,157,98),(2,14),(27,14))
        line(surface,(199,142,86),(2,14),(2,33))
        line(surface,(114,72,48),(3,34),(27,34))
        rect(surface,(218,174,111),(4,16,22,17))
        rect(surface,(91,64,49),(5,17,20,15))
        rect(surface,(148,181,190),(6,18,18,13))
        line(surface,(218,214,186),(8,20),(14,20))
        rect(surface,(239,210,148),(20,20,2,2))
        poly(surface,(112,139,151),[(6,27),(12,21),(17,26),(20,24),(23,27),(23,30),(6,30)])
        poly(surface,(218,224,208),[(9,24),(12,21),(15,24),(12,23)])
        poly(surface,(83,119,102),[(6,26),(10,25),(16,28),(23,25),(23,30),(6,30)])
        poly(surface,(157,185,178),[(17,27),(19,27),(17,29),(19,30),(9,30),(14,29)])
        for x,y in ((7,26),(9,27),(21,26),(23,25)):
            poly(surface,(57,90,74),[(x,y),(x-1,y+3),(min(23,x+1),y+3)])
    elif kind=='clock':
        poly(surface,(86,54,42),[(5,36),(5,20),(10,14),(20,14),(25,20),(25,36)])
        poly(surface,(153,99,61),[(7,35),(7,21),(11,16),(19,16),(23,21),(23,35)])
        pygame.draw.ellipse(surface,(199,153,88),(7,17,16,15))
        pygame.draw.ellipse(surface,(227,213,177),(9,19,12,11))
        for x,y in ((15,19),(10,24),(19,24),(15,28)):
            rect(surface,(112,98,80),(x,y,1,1))
        line(surface,(255,241,209),(10,22),(12,20))
        line(surface,INK,(15,21),(15,24))
        line(surface,INK,(15,24),(18,26))
        line(surface,(187,123,71),(8,32),(8,34))
        rect(surface,(161,104,65),(3,35,24,3))
    elif kind=='chest':
        poly(surface,(109,67,47),[(2,24),(13,29),(28,22),(28,30),(13,38),(2,32)])
        poly(surface,(193,135,76),[(2,24),(17,16),(28,22),(13,30)])
        line(surface,(223,173,96),(3,24),(13,29))
        line(surface,(73,51,39),(13,30),(13,37))
        line(surface,(149,94,55),(6,23),(17,28))
        line(surface,(159,101,59),(11,20),(22,25))
        line(surface,(76,54,42),(3,27),(13,32))
        line(surface,(76,54,42),(13,32),(27,24))
        line(surface,(146,91,55),(15,35),(26,29))
        for x,y in ((4,25),(25,23)):
            rect(surface,(91,89,76),(x,y,2,6))
            rect(surface,(169,158,121),(x,y+3,1,1))
        rect(surface,(206,161,91),(18,28,4,4))
        rect(surface,(85,65,47),(19,29,1,2))
    elif kind=='candle':
        rect(surface,(117,78,46),(13,26,4,10))
        rect(surface,(186,137,68),(8,35,14,3))
        rect(surface,(224,173,91),(9,25,12,3))
        rect(surface,(244,224,174),(12,16,6,9))
        line(surface,(237,188,111),(10,25),(19,25))
        line(surface,(232,183,98),(14,28),(14,34))
        line(surface,(217,179,111),(9,35),(19,35))
        rect(surface,(205,177,132),(16,18,2,7))
        rect(surface,(255,242,200),(12,17,1,5))
        rect(surface,(72,55,45),(15,15,1,2))
        poly(surface,(251,179,79),[(15,8),(18,13),(16,16),(13,15)])
        rect(surface,(255,230,150),(15,12,2,3))
    elif kind=='weaving':
        line(surface,(91,57,41),(3,20),(27,8),2)
        poly(surface,(162,97,83),[(5,20),(25,10),(25,28),(5,38)])
        for y in (22,34):
            line(surface,(219,175,117),(5,y),(25,y-10),2)
        for x in (9,15,21):
            y=29-x//2
            poly(surface,(101,128,116),[(x-3,y+4),(x,y-1),(x+3,y+1),(x,y+7)])
            rect(surface,(227,191,139),(x,y+3,1,1))
        for x in range(6,26,2):
            top=20-(x-5)//2
            for y in range(top+4,top+16,3):
                rect(surface,(185,119,96),(x,y,1,1))
            y=38-(x-5)//2
            line(surface,(220,175,125),(x,y),(x,y+1+x%3))
    return surface

@lru_cache(maxsize=4)
def wall_decoration(kind, slope):
    front = decoration_art(kind)
    sprite = pygame.Surface((33, 56), pygame.SRCALPHA)
    if kind == 'painting':
        for x in range(front.get_width()):
            y = round(8 + slope * (x - 15) / 2)
            column = front.subsurface((x, 0, 1, 40))
            sprite.blit(column, (x + 3, y + 3))
        # The shadow uses the same silhouette as the frame, offset down the boards.
        sprite.fill((52, 36, 29, 140), special_flags=pygame.BLEND_RGBA_MIN)
    for x in range(front.get_width()):
        y = round(8 + slope * (x - 15) / 2)
        column = front.subsurface((x, 0, 1, 40))
        edge = column.copy()
        edge.fill((139, 109, 91), special_flags=pygame.BLEND_RGB_MULT)
        sprite.blit(edge, (x + 2, y))
        sprite.blit(column, (x, y))
    return sprite


@lru_cache(maxsize=1)
def room_bookshelf():
    front = decoration_art('bookshelf')
    sprite = pygame.Surface((40, 63), pygame.SRCALPHA)
    # The front follows the back wall. The exposed end runs along the other floor axis.
    poly(sprite, (115, 77, 51), [(30,29),(37,26),(37,58),(30,62)])
    for x,y in ((32,32),(35,30),(34,43)):
        line(sprite, (137,94,62), (x,y), (x,y+14))
    for x in range(3, 27):
        sprite.blit(front.subsurface((x, 4, 1, 33)), (x+4, 18+(x-3)//2))
    # Draw the top above the shelving so its edge follows the front.
    poly(sprite, (173, 125, 78), [(7,18),(30,30),(37,27),(14,15)])
    line(sprite, (152,102,64), (16,19), (32,27))
    line(sprite, (206, 156, 101), (7,18), (30,30))
    return sprite


def draw_room_chair(s, x, y, z, dining):
    def point(u, v, height=0):
        return x + (u-v)*z, y + ((u+v)/2-height)*z

    feet = [(-4,-4),(4,-4),(-4,4),(4,4)]
    for u, v in feet:
        shadow(s, *point(u,v), 7*z, 4*z)
        poly(s, (96, 63, 44), [point(u-.5,v), point(u+.7,v),
                              point(u+1,v,8), point(u-1,v,8)])
        line(s, (154, 104, 64), point(u-.4,v,1), point(u-.7,v,7))
    line(s, (113,76,48), point(-4,4,3), point(4,4,3))

    def backrest():
        # The dining chairs face -v, and the hearth chairs face -u.
        def back_point(u, height):
            return point(u, 4, height) if dining else point(4, u, height)

        for u in (-4, 4):
            line(s, (103, 66, 44), back_point(u,7), back_point(u,17), max(1, round(2*z)))
        for u in (-2, 0, 2):
            line(s, (140,91,55), back_point(u,8), back_point(u,14))
        poly(s, (156, 104, 63), [back_point(-5,17), back_point(5,17),
                                 back_point(5,13), back_point(-5,13)])
        line(s, (209, 153, 96), back_point(-5,17), back_point(5,17))
        line(s, (125, 81, 51), back_point(-3,14), back_point(3,14))

    for a, b in ((-5,5), (5,-5)):
        poly(s, (113, 76, 49), [point(a,5,8), point(5,b,8),
                               point(5,b,6), point(a,5,6)])
    poly(s, (133, 143, 97), [point(u,v,8) for u,v in ((-5,-5),(5,-5),(5,5),(-5,5))])
    line(s, (180, 182, 120), point(-4,4,8), point(4,4,8))
    for v in (-2, 0, 2):
        line(s, (151,155,107), point(-3,v,8), point(3,v,8))
    backrest()


@lru_cache(maxsize=8)
def room_table(corners, z):
    left = math.floor(min(x for x,y in corners)-8*z)
    upper = math.floor(min(y for x,y in corners)-27*z)
    width = math.ceil(max(x for x,y in corners)+8*z)-left
    height = math.ceil(max(y for x,y in corners)+5*z)-upper
    sprite = pygame.Surface((width,height), pygame.SRCALPHA)
    origin_x,origin_y = corners[0]

    def point(u, v, h=0):
        return origin_x-left+(u-v)*18*z, origin_y-upper+((u+v)*9-h)*z

    feet = ((.20,.16),(1.80,.16),(.20,.84),(1.80,.84))
    for u,v in feet:
        shadow(sprite,*point(u,v),10*z,5*z)
    for u,v in feet:
        poly(sprite,(84,55,39),[point(u-.05,v),point(u+.055,v),
                               point(u+.095,v,15),point(u-.095,v,15)])
        poly(sprite,(138,91,55),[point(u-.05,v),point(u-.005,v,1),
                                 point(u+.025,v,14),point(u-.095,v,15)])
        line(sprite,(167,112,65),point(u-.045,v,3),point(u-.07,v,12))
    poly(sprite,(107,67,44),[point(.15,.84,15),point(1.85,.84,15),
                             point(1.85,.84,10),point(.15,.84,10)])
    line(sprite,(143,93,57),point(.19,.84,11),point(1.81,.84,11))

    for a,b,color in (((0,1),(2,1),(133,83,51)),((2,1),(2,0),(156,104,64))):
        poly(sprite,color,[point(*a,17),point(*b,17),point(*b,13),point(*a,13)])
        line(sprite,shade(color,-35),point(*a,13),point(*b,13))
        line(sprite,shade(color,16),point(*a,15),point(*b,15))
    colors = ((183,127,79),(201,148,92),(191,136,84),(206,153,97))
    for i,color in enumerate(colors):
        v = i/4
        poly(sprite,color,[point(0,v,17),point(2,v,17),
                           point(2,v+.25,17),point(0,v+.25,17)])
        line(sprite,shade(color,-26),point(0,v,17),point(2,v,17))
        for u,d,length,delta in ((.09,.06,.52,17),(.77,.18,.60,-15),(1.45,.11,.41,16)):
            start = u+(i%2)*.10
            line(sprite,shade(color,delta),point(start,v+d,17),point(start+length,v+d,17))
        u = .42+i*.34
        line(sprite,shade(color,-22),point(u-.14,v+.13,17),point(u,v+.10,17))
        line(sprite,shade(color,-22),point(u,v+.10,17),point(u+.16,v+.13,17))
    line(sprite,(229,180,116),point(0,1,17),point(2,1,17))
    line(sprite,(212,160,101),point(2,1,17),point(2,0,17))

    # Folded linen and a glazed jug share the same plane as the place settings.
    poly(sprite,(183,171,142),[point(.11,.22,17),point(.37,.22,17),
                               point(.37,.48,17),point(.11,.48,17)])
    line(sprite,(224,209,175),point(.13,.42,17),point(.35,.42,17))
    x,y = point(1.08,.31,17)
    pygame.draw.ellipse(sprite,(130,86,52),(round(x-4*z),round(y-1*z),round(9*z),round(3*z)))
    pygame.draw.ellipse(sprite,(71,91,83),(round(x),round(y-6*z),round(5*z),round(5*z)),1)
    pygame.draw.ellipse(sprite,(86,123,111),(round(x-3*z),round(y-7*z),round(6*z),round(9*z)))
    rect(sprite,(118,151,132),(x-2*z,y-6*z,z,4*z))
    pygame.draw.ellipse(sprite,(59,79,73),(round(x-2*z),round(y-8*z),round(4*z),round(3*z)))
    line(sprite,(172,189,150),(x-z,y-7*z),(x+z,y-7*z))
    return sprite, (left,upper)


@lru_cache(maxsize=24)
def room_hearth(z, lit, frame):
    # u follows the left wall and d runs from the wall into the room.
    s = pygame.Surface((math.ceil(70*z), math.ceil(69*z)), pygame.SRCALPHA)
    origin = round(21*z), round(48*z)

    def point(u, d, h):
        return origin[0] + (u+d)*z, origin[1] + ((d-u)/2-h)*z

    def face(color, coords):
        poly(s, color, [point(*p) for p in coords])

    shadow(s, *point(0,14,0), 55*z, 15*z)
    face((89, 85, 80), [(-18,0,0),(-18,25,0),(-18,25,3),(-18,0,3)])
    face((124, 113, 99), [(-18,25,0),(18,25,0),(18,25,3),(-18,25,3)])
    face((165, 153, 133), [(-18,0,3),(-18,25,3),(18,25,3),(18,0,3)])
    for u in (-10, 2, 12):
        line(s, (122, 112, 98), point(u,13,3), point(u,25,3))
    line(s, (194, 179, 153), point(-17,24,3), point(17,24,3))

    # Side and face are separate courses with staggered mortar joints.
    for side, length in ((True, 13), (False, 32)):
        def stone(u, h):
            return (-16,u,h) if side else (u-16,13,h)

        face((77, 75, 70), [stone(0,3),stone(length,3),stone(length,32),stone(0,32)])
        for row, (low, high) in enumerate(((3,8),(8,14),(14,20),(20,26),(26,32))):
            start = 0
            for i, end in enumerate((*range(4+row%2*3, length, 8), length)):
                base = (115, 113, 104) if side else (150, 147, 133)
                color = shade(base, ((i*13 + row*7)%23)-11)
                face(color, [stone(start,low), stone(end-.6,low),
                             stone(end-.6,high-.7), stone(start,high-.7)])
                if end-start > 2:
                    line(s, shade(color, 18), point(*stone(start+.7,high-1)),
                         point(*stone(end-1.3,high-1)))
                start = end

    # Recessed arch, inner jamb, soot-dark back, and the floor of the firebox.
    opening = [(-10,13,4),(10,13,4),(10,13,16),(7,13,21),
               (3,13,23),(-3,13,23),(-7,13,21),(-10,13,16)]
    face((49, 43, 42), opening)
    face((92, 76, 67), [(-10,13,4),(-6,9,7),(-6,9,17),(-7,13,21),(-10,13,16)])
    face((67, 56, 50), [(-10,13,4),(10,13,4),(7,9,7),(-6,9,7)])
    line(s, (111, 91, 74), point(-9,13,4), point(9,13,4))
    for a,b in zip(opening[2:], opening[3:]):
        line(s, (181, 169, 147), point(a[0],a[1],a[2]+1), point(b[0],b[1],b[2]+1))
    face((102, 91, 79), [(-17,14,29),(17,14,29),(17,14,33),(-17,14,33)])
    face((177, 168, 147), [(-17,-1,33),(-17,14,33),(17,14,33),(17,-1,33)])
    line(s, (206, 192, 166), point(-16,14,33), point(16,14,33))
    line(s, (53, 41, 37), point(-6,11,6), point(5,11,6), max(1, round(2*z)))
    if lit:
        line(s, (192, 91, 46), point(-6,11,6), point(5,11,6))
        face((226, 128, 58), [(-6,11,6),(-5,11,12),(-2,11,10),
                              (0,11,16+frame),(3,11,10),(5,11,12),(6,11,6)])
        face((255, 190, 98), [(-4,11,6),(-1,11,12),(1,11,9),(4,11,6)])
    return s, origin


@lru_cache(maxsize=12)
def stew_steam(frame):
    """Two short pixel wisps that rise and fade in a repeating cycle."""
    sprite = pygame.Surface((11, 13), pygame.SRCALPHA)
    for offset, x in ((0, 4), (6, 7)):
        age = (frame + offset) % 12
        y = 10 - (age * 2 // 3)
        drift = (0, 1, 1, 0)[age // 3]
        alpha = min(6, age + 1, 12 - age) * 17
        pygame.draw.lines(sprite, (255, 239, 206, alpha), False,
                          ((x, y + 2), (x + drift, y + 1), (x + drift - 1, y)))
    return sprite


class Scene:
    def __init__(self, resident_skins=None):
        self.resident_skins = resident_skins
        self.x=79.;self.y=14.;self.zoom=1.25;self.room=False;self.outdoor=None
        self.hits={};self.house_hit=None;self.hover=None
        self.background = pygame.Surface((640, 400))
        self.background_key = None
        self.room_background = pygame.Surface((640, 400))
        self.room_background_key = None
    def project(self,x,y):
        z=self.zoom;return (320+(x-self.x)*16*z,275+(y-self.y)*16*z)
    def iso(self,cell,world):
        z=self.zoom
        return (320+(cell[0]-cell[1]-(world.house['width']-7)/2)*18*z,95+(cell[0]+cell[1])*9*z)
    def enter(self):
        if not self.room:self.outdoor=(self.x,self.y,self.zoom);self.room=True;self.zoom=1.45
    def leave(self):
        if self.room:
            self.room=False
            if self.outdoor:self.x,self.y,self.zoom=self.outdoor
    def zoom_at(self,factor):
        self.zoom=max(.6,min(2.4,self.zoom*factor))
    def draw(self,app):
        self.hits={};self.house_hit=None
        self.interior(app) if self.room else self.outside(app)
    def draw_background(self,s,light,daylight):
        s.blit(sky_image(round(daylight*24)),(0,0))
        def color(day,night):
            return mix(night,day,light/12)
        layers=((.08,175,58,(144,174,185),(60,75,108)),
                (.18,212,43,(101,147,150),(43,65,91)),
                (.32,253,27,(71,119,109),(31,59,68)))
        for layer,(parallax,base,amp,day,night) in enumerate(layers):
            if layer == 2:
                tributary(s, (self.x - 79) * 1.8, light / 12)
            offset=self.x*16*parallax
            def ridge(x):
                wx=x+offset
                return base+math.sin(wx*.012+layer)*amp+math.sin(wx*.033)*amp*.32
            c=color(day,night)
            ridge_surface(s,ridge,offset,layer,c,daylight)
            if layer:
                spacing=22+layer*8
                trees=mix(c,(23,44,54),.28)
                for i in range(int(offset)//spacing-1,(int(offset)+660)//spacing+1):
                    x=i*spacing+(i*13)%17-offset;y=ridge(x)+7
                    height=12+(i*17)%23+layer*6
                    poly(s,trees,[(x,y-height),(x-height*.18,y-height*.46),
                                 (x-height*.11,y-height*.46),(x-height*.28,y),
                                 (x+height*.28,y),(x+height*.1,y-height*.46),
                                 (x+height*.17,y-height*.46)])
    def outside(self,app):
        s,w=app.canvas,app.world;time=app.anim;z=self.zoom
        daylight=(1+math.cos((w.hour()-13)*math.pi/12))/2
        light=round(daylight*12)
        def color(day,night):
            return mix(night,day,light/12)
        ambient=color((255,255,255),(140,162,201))
        background_key=(self.x,light)
        if self.background_key!=background_key:
            self.draw_background(self.background,light,daylight)
            self.background_key=background_key
        s.blit(self.background,(0,0))
        left=max(0,int(self.x-340/(16*z))-2);right=min(w.width,int(self.x+340/(16*z))+3)
        key=(left,tuple(w.heights[left:right+1]),z,round(self.x*16*z),round(self.y*16*z),light)
        if getattr(self,'terrain_key',None)!=key:
            target=s;s=pygame.Surface((640,400),pygame.SRCALPHA)
            soil=color((129,95,71),(71,55,62))
            stone=color((106,112,104),(48,59,74))
            snow=mix((125,156,186),(226,236,229),min(1,light/10))
            snow_edge=color((169,199,194),(69,98,133))
            grass=color((89,125,68),(47,79,74))
            for x in range(left, right):
                ground = w.ground(x)
                px, py = self.project(x, ground)
                nextground = w.ground(x + 1)
                slope = nextground - ground if abs(nextground - ground) <= 1 else 0
                rise = slope * 16 * z
                width = max(1, round(px + 16 * z) - round(px))
                end = px + width
                poly(s, shade(soil, -9), [(px, py), (end, py + rise), (end, 400), (px, 400)])
                # Sample the same rock seam on both sides of each world column.
                tile_height = 16 * z
                seam = [tile_height * (2.35 + .8 * math.sin((x + dx / width) * .47)
                                       + .16 * math.sin((x + dx / width) * 8.1))
                        for dx in range(0, width, 3)]
                for depth in range(max(0, math.ceil((400 - py) / (16 * z)))):
                    yy = py + depth * 16 * z + max(0, rise)
                    if yy >= 400:
                        break
                    if yy + 16 * z < 0:
                        continue
                    variant = (x * 31 + depth * 17 + x * depth * 13) % 9
                    size = math.ceil(tile_height)
                    soil_tile = earth_tile(False, shade(soil, -min(depth, 5) * 3), variant, size)
                    rock_tile = earth_tile(True, shade(stone, (depth % 4) * 2 - 6), variant, size)
                    height = max(1, round(yy + tile_height) - round(yy))
                    if (depth + 1) * tile_height <= min(seam) or depth * tile_height >= max(seam):
                        tile = soil_tile if depth * tile_height < min(seam) else rock_tile
                        s.blit(tile, (round(px), round(yy)), (0, 0, width, height))
                        continue
                    for dx, boundary in zip(range(0, width, 3), seam):
                        column = min(3, width - dx)
                        split = max(0, min(height, round(boundary - depth * tile_height)))
                        s.blit(soil_tile, (round(px) + dx, round(yy)), (dx, 0, column, split))
                        s.blit(rock_tile, (round(px) + dx, round(yy) + split),
                               (dx, split, column, height - split))
                        if 0 < split < height:
                            rect(s, shade(stone, -12), (round(px) + dx, round(yy) + split, column, 1))
                if not 93 <= x <= 105:
                    snow_bank(s, px, py, width, rise, z, snow, snow_edge, grass, x)
            # Bake static features into the terrain layer behind residents and resources.
            for x, kind in WINTER_FEATURES:
                if left <= x < right:
                    px, py = self.project(x, w.surface(x))
                    sprite = scale(winter_feature(kind, snow, snow_edge, ambient), z)
                    s.blit(sprite, (round(px - sprite.get_width() / 2),
                                    round(py + 2*z) - sprite.get_height()))
            self.terrain_image=s;self.terrain_key=key;s=target
        s.blit(self.terrain_image,(0,0))
        ravine_water(s, self.project, w.surface(94), w.ground(99), z, time, light / 12)
        for x in range(max(92,left),min(108,right)):
            px,py=self.project(x,w.surface(x))
            rect(s,(102,71,49),(px,py,17*z,5*z));rect(s,(188,147,87),(px,py,15*z,2*z))
            if x%3==2:
                rect(s,(89,65,49),(px,py-14*z,2*z,16*z))
            line(s,(161,124,77),(px,py-11*z),(px+16*z,py-11*z),max(1,round(z)))
        for x in range(left,right):
            if x%7==1 and not (65<=x<=81 or 90<=x<=108):
                px,py=self.project(x,w.surface(x));spr=scale(tinted_sprite(tree((x // 7) % 8, round(2 * math.sin(time * 1.45 + x))),ambient),z*.8)
                shadow(s,px+5*z,py+2*z,44*z,9*z)
                s.blit(spr,(round(px-spr.get_width()/2),round(py-spr.get_height()+4*z)))
                if (x // 7) % 2 == 0:
                    for i in range(3):
                        age = (time * .22 + i * .34 + x * .13) % 1
                        lx = px + z * (age * 25 + math.sin(age * 10 + i) * 7)
                        ly = py + z * (-46 + age * 43)
                        leaf = color((161, 133, 75), (113, 111, 78))
                        line(s, leaf, (lx - 1, ly), (lx + 1, ly + math.sin(age * 14)))
        # Resource artwork follows actual amounts.
        for r in w.resources:
            if not left<=r['x']<=right or r['amount']<=0:continue
            px,py=self.project(r['x']+.5,w.surface(r['x']))
            if r['kind']=='stone':
                poly(s,(74,83,79),[(px-8*z,py),(px-7*z,py-8*z),(px+2*z,py-11*z),(px+9*z,py-3*z),(px+8*z,py)])
                poly(s,(161,166,143),[(px-7*z,py-8*z),(px+2*z,py-11*z),(px+5*z,py-5*z),(px-4*z,py-4*z)])
                line(s,(114,125,114),(px-4*z,py-3*z),(px+5*z,py-4*z))
            elif r['kind']=='food':
                for ox,oy in ((-5,0),(0,-3),(4,1)):
                    pygame.draw.circle(s,(57,104,66),(round(px+ox*z),round(py-4*z+oy*z)),max(1,round(5*z)))
                    rect(s,(193,113,80),(px+(ox-1)*z,py+(-5+oy)*z,2*z,2*z))
            else:
                for k in range(3):
                    rect(s,(112,76,47),(px-6*z+k*4*z,py-4*z,4*z,4*z))
                    rect(s,(201,165,103),(px-6*z+k*4*z,py-4*z,3*z,z))
        hx,hy=self.project(w.house['x'],w.surface(w.house['x']))
        image=scale(tinted_sprite(house_art(w.house['expanded'],w.night()),ambient),z)
        self.house_hit=pygame.Rect(round(hx+(16-62)*z),round(hy-image.get_height()+5*z),*image.get_size())
        shadow(s,self.house_hit.centerx,hy+3*z,image.get_width()*1.17,19*z)
        shadow(s,self.house_hit.centerx,hy+2*z,image.get_width()*.78,6*z)
        s.blit(image,self.house_hit)
        if w.fire['lit']:
            chimney_x=(117 if w.house['expanded'] else 89)*z+self.house_hit.left
            chimney_smoke(s,chimney_x,self.house_hit.top,z,time)
        if w.night():
            for x in (33,92):
                warm_light(s,self.house_hit.left+x*z,self.house_hit.top+66*z,49*z,43*z)
        # A snow cap on the roof follows the camera and house expansion.
        roof_y=self.house_hit.top+round(12*z)
        line(s,color((224,235,230),(137,165,196)),(self.house_hit.left+round(28*z),roof_y),(self.house_hit.right-round(27*z),roof_y),max(2,round(3*z)))
        # Extension changes the real house dimensions only once work completes.
        p=w.project
        if not p['complete']:
            xx,yy=self.project(w.house['x']+4,w.surface(w.house['x']+4))
            if p['paid']:
                for dx in (0,28):rect(s,(106,77,51),(xx+dx*z,yy-43*z,3*z,43*z))
                for dy in (5,25,43):line(s,(176,139,86),(xx,yy-dy*z),(xx+31*z,yy-dy*z),max(1,round(2*z)))
                if p['progress']>p['total']*.45:
                    poly(s,(137,112,76),[(xx-4*z,yy-43*z),(xx+15*z,yy-63*z),(xx+36*z,yy-43*z)])
                line(s,(119,88,57),(xx,yy),(xx+31*z,yy-43*z),max(1,round(z)))
            else:
                for dx in (0,29):rect(s,(172,138,84),(xx+dx*z,yy-7*z,2*z,7*z))
        for a in w.agents:
            if a.place['zone']!='outside':continue
            x=app.place(a)['x'];px,py=self.project(x,w.surface(x))
            kind=(a.action or {}).get('kind','idle');moving=a.action and abs(a.action.get('target',x)-x)>.08
            act='move' if moving else 'gather' if kind=='gather' else 'greet' if kind=='greet' else 'build' if kind=='build' else 'idle'
            self.actor(app,a,(px,py),act,a.facing,z)
        for pet in w.pets:
            if pet['place']['zone']!='outside':continue
            px,py=self.project(pet['place']['x'],w.surface(pet['place']['x']))
            src=scale(pet_art(pet['kind'],pet['pose'],int(time*4)%2,pet['id']),z*.5)
            s.blit(src,(round(px-src.get_width()/2),round(py-src.get_height())))
        winter_particles(s,time,daylight)
        if self.house_hit.collidepoint(app.mouse):
            pygame.draw.rect(s,(248,216,137),self.house_hit,1);app.text('クリックで室内を観察',self.house_hit.x,self.house_hit.y-13,10)
        for key,hit in self.hits.items():
            if hit.collidepoint(app.mouse):pygame.draw.rect(s,(248,216,137),hit,1)
    def actor(self,app,a,foot,kind,direction,z):
        frame=int(app.anim*(5 if kind in ('move','gather','build','cook','eat') else 1))%4
        expression='hungry' if a.needs['hunger']>65 else 'sleepy' if a.needs['fatigue']>65 else 'happy'
        blink = (app.anim + a.id*1.7) % 4.3 >= 4.15
        source = self.resident_skins.frame(a.id, kind, direction, frame) if self.resident_skins else None
        if source is None:
            if kind == 'sleep':
                source = sleeper(a.id, frame%2)
            elif kind == 'eat':
                source = meal_sprite(a.id, 'room_meal', 'down', frame)
            else:
                source = person(a.id, kind, direction, frame, expression, blink)
        spr=scale(source,z*.5);hit=pygame.Rect(round(foot[0]-spr.get_width()/2),round(foot[1]-spr.get_height()),*spr.get_size())
        if kind == 'eat':
            # Lift the seated pose to the chair cushion while keeping the floor shadow in place.
            hit.y -= round(4*z)
        if not hit.colliderect(app.canvas.get_rect()):return
        shadow(app.canvas,*foot,26*z,9*z)
        shadow(app.canvas,*foot,13*z,4*z)
        if a.id==app.selected:pygame.draw.ellipse(app.canvas,(248,215,119),(round(foot[0]-9*z),round(foot[1]-3*z),round(18*z),round(5*z)),1)
        app.canvas.blit(spr,hit);self.hits[a.id]=hit
        if a.id==app.selected:app.text(('ハル','アオ')[a.id],hit.x,hit.y-13,10)
    def draw_room_background(self, w):
        z = self.zoom
        key = (z, w.house['width'], w.night(), tuple(w.decorations))
        s = self.room_background
        if key == self.room_background_key:
            return s

        s.blit(room_backdrop(w.night()), (0, 0))
        shadow(s,320,106+(w.house['width']+5)*9*z,285*z,44*z)
        # Long staggered floorboards follow the isometric x axis.
        def floor_point(x, y):
            return self.iso((x, y), w)

        width = w.house['width']
        for row in range(21):
            y = row / 3
            next_y = (row + 1) / 3
            start = 0
            for end in (*range(1 + row % 3, width, 3), width):
                corners = [floor_point(u, v) for u, v in
                           ((start, y), (end, y), (end, next_y), (start, next_y))]
                tone = (row * 23 + end * 17) % 23 - 11
                face = shade((169, 118, 78), tone - (8 if row < 3 else 0))
                poly(s, face, corners)
                line(s, shade(face, -31), corners[2], corners[3])
                line(s, shade(face, -24), corners[1], corners[2])
                line(s, shade(face, 14), floor_point(start, y + .055), floor_point(end, y + .055))
                for grain in range(3):
                    gx = start + (end - start) * (.17 + grain * .22)
                    gy = y + (.13 if grain % 2 else .24)
                    line(s, shade(face, -13), floor_point(gx, gy),
                         floor_point(min(end - .06, gx + .27), gy))
                start = end
        for x in range(w.house['width']):
            px,py=self.iso((x,0),w)
            poly(s,(112,82,60),[(px,py-23*z),(px+18*z,py-14*z),(px+18*z,py+9*z),(px,py)])
            line(s,(209,174,117),(px,py-23*z),(px+18*z,py-14*z),2)
            for yy in (17,10,3):
                line(s,(94,66,49),(px,py-yy*z),(px+18*z,py+(9-yy)*z))
                line(s,(157,115,73),(px,py-(yy-1)*z),(px+18*z,py+(10-yy)*z))
        for y in range(7):
            px,py=self.iso((0,y),w)
            poly(s,(134,96,63),[(px-18*z,py-14*z),(px,py-23*z),(px,py),(px-18*z,py+9*z)])
            for yy in (17,10,3):
                line(s,(112,78,53),(px-18*z,py+(9-yy)*z),(px,py-yy*z))
        # Grain and knots follow the direction of the wall boards.
        for side, length in ((0, width), (1, 7)):
            for index in range(length):
                px, py = self.iso((0, index) if side else (index, 0), w)
                sign = -1 if side else 1
                for row in range(3):
                    inset = 3 + (index * 7 + row * 5) % 8
                    x = px + sign * inset * z
                    y = py + (inset / 2 - 20 + row * 7) * z
                    line(s, (121, 86, 58), (x, y), (x + sign * 5 * z, y + 2.5 * z))
                    if (index + row) % 3 == 0:
                        rect(s, (85, 62, 47), (x, y, 2 * z, z))
            # Timber posts cap the board ends and break up the long wall runs.
            for index in (0, *range(3, length, 3), length):
                px, py = self.iso((0, index) if side else (index, 0), w)
                poly(s, (83, 57, 42), [(px-2*z,py-24*z),(px+2*z,py-24*z),
                                       (px+2*z,py),(px-2*z,py)])
                line(s, (154, 109, 71), (px-z,py-23*z), (px-z,py-z))
        # Small windows reflect the same world's clock.
        for cell in ((2,0),(5,0)):
            px,py=self.iso(cell,w);poly(s,(89,68,53),[(px+2*z,py-18*z),(px+14*z,py-12*z),(px+14*z,py+2*z),(px+2*z,py-4*z)])
            poly(s,(65,89,121) if w.night() else (151,197,192),[(px+4*z,py-15*z),(px+12*z,py-11*z),(px+12*z,py-2*z),(px+4*z,py-6*z)])
        # Rug spans the communal hearth and dining area.
        px,py=self.iso((2,2),w)
        poly(s,(143,92,76),[(px,py),(px+70*z,py+35*z),(px+16*z,py+62*z),(px-54*z,py+27*z)])
        poly(s,(196,145,103),[(px,py+5*z),(px+60*z,py+35*z),(px+16*z,py+56*z),(px-44*z,py+27*z)])
        # Woven geometric repeats and short fringe on the rug's visible edges.
        for row in range(4):
            for col in range(5):
                cx = px + (col * 12 - row * 12) * z
                cy = py + (11 + (col + row) * 6) * z
                poly(s, (169, 109, 84), [(cx, cy - 3*z), (cx + 6*z, cy),
                       (cx, cy + 3*z), (cx - 6*z, cy)])
                rect(s, (221, 172, 117), (cx-z, cy-z, 2*z, 2*z))
        for i in range(1, 19):
            cx, cy = px + (-54 + i * 3.7) * z, py + (27 + i * 1.85) * z
            line(s, (218, 169, 114), (cx, cy), (cx - 2*z, cy + z))

        # Lighting is part of the cached floor plate, so it never covers actors,
        # props or the UI and does not add per-frame work.
        window_light(s, floor_point, 2, w.night())
        if 'bookshelf' not in w.decorations:
            window_light(s, floor_point, 5, w.night())

        for kind in w.decorations:
            item=DECORATIONS.get(kind)
            if item is None:continue
            px,py=self.iso(item['cell'],w)
            if kind == 'painting':
                slope = 1 if item['cell'][1] == 0 else -1
                sprite = scale(wall_decoration(kind, slope), z*.6)
                px += slope*9*z
                py += 6*z
            elif kind == 'clock':
                sprite = scale(wall_decoration(kind, 1), z*.64)
                py += 12*z
                shadow(s,px,py-5*z,17*z,5*z)
            elif kind == 'bookshelf':
                sprite = scale(room_bookshelf(), z*.7)
                px += 2*z
                py += 12*z
                shadow(s,px,py-3*z,19*z,6*z)
            else:
                sprite=scale(decoration_art(kind),z*.7)
                if item.get('wall'):
                    px+=(-9 if item['cell'][0]==0 else 9)*z
                    py-=3*z
                else:
                    shadow(s,px,py,24*z,10*z)
            s.blit(sprite,(round(px-sprite.get_width()/2),round(py-sprite.get_height())))

        self.room_background_key = key
        return s

    def interior(self,app):
        s,w=app.canvas,app.world;z=self.zoom
        s.blit(self.draw_room_background(w), (0, 0))

        def block(cell,color,height=12):
            px,py=self.iso(cell,w);py+=9*z
            shadow(s,px+4*z,py+2*z,37*z,15*z)
            poly(s,tuple(max(0,c-30) for c in color),[(px-14*z,py),(px,py+7*z),(px,py+(7-height)*z),(px-14*z,py-height*z)])
            poly(s,tuple(max(0,c-15) for c in color),[(px,py+7*z),(px+14*z,py),(px+14*z,py-height*z),(px,py+(7-height)*z)])
            poly(s,color,[(px,py-(height+7)*z),(px+14*z,py-height*z),(px,py+(7-height)*z),(px-14*z,py-height*z)])
            return px,py
        px,py=self.iso((0,1.5),w)
        hearth, origin = room_hearth(z, w.fire['lit'], int(app.anim*4)%2 if w.fire['lit'] else 0)
        s.blit(hearth, (round(px)-origin[0], round(py)-origin[1]))
        for i in range(2):
            blanket = ((138,157,113),(113,153,157))[i]
            bx,by=block((1+i,4),blanket,5)
            def bed_point(x, y):
                return bx+x*z, by+y*z

            poly(s,shade(blanket,-24),[bed_point(-11,-4),bed_point(0,2),
                                       bed_point(0,6),bed_point(-11,0)])
            for offset in (-5, 0, 5):
                line(s, shade(blanket, 21), bed_point(offset,offset*.5-1),
                     bed_point(offset+6,offset*.5-4))
                line(s, shade(blanket,-14), bed_point(offset,offset*.5),
                     bed_point(offset+5,offset*.5-2.5))
            line(s, (96, 70, 51), (bx-12*z, by+z), (bx, by+7*z), 2)
            line(s, (145, 98, 61), (bx, by+7*z), (bx+13*z, by), 2)
            for x,y in ((-11,1),(0,7),(12,1)):
                line(s,(101,68,48),bed_point(x,y),bed_point(x,y+3),max(1,round(2*z)))
            poly(s,(177,161,135),[bed_point(-9,-8),bed_point(0,-13),
                                 bed_point(8,-9),bed_point(0,-4)])
            poly(s,(232,219,188),[bed_point(-8,-9),bed_point(0,-13),
                                 bed_point(7,-10),bed_point(0,-6)])
            line(s,(249,234,205),bed_point(-6,-9),bed_point(0,-12))
        px,py=block((6,1),(152,144,113),18)
        pygame.draw.ellipse(s,(58,67,62),(round(px-10*z),round(py-24*z),round(20*z),round(11*z)))
        pygame.draw.ellipse(s,(172,111,68),(round(px-7*z),round(py-22*z),round(14*z),round(5*z)))
        if w.kitchen['paid']:
            for i in range(2):
                rect(s,(213,209,179),(px+(i*5-3)*z,py-(27+(app.anim*6+i*7)%10)*z,2*z,3*z))
        bx,by=block((6,5),(145,105,66),12)
        def chest_point(x,y):
            return bx+x*z, by+y*z

        poly(s,(166,119,73),[chest_point(0,-20),chest_point(15,-12.5),
                             chest_point(0,-5),chest_point(-15,-12.5)])
        for x,y in ((-10,-14),(-5,-16.5),(0,-19)):
            line(s,(129,85,54),chest_point(x,y),chest_point(x+13,y+6.5))
            line(s,(188,139,86),chest_point(x+2,y),chest_point(x+11,y+4.5))
        for side,color in ((-1,(107,72,48)),(1,(128,89,56))):
            poly(s,color,[chest_point(15*side,-12.5), chest_point(0,-5),
                          chest_point(0,-2), chest_point(15*side,-9.5)])
            line(s,(195,146,90),chest_point(15*side,-12.5),chest_point(0,-5))
            line(s,(91,62,44),chest_point(13*side,-4),chest_point(side,2))
            line(s,(139,96,61),chest_point(12*side,-2),chest_point(4*side,2))
            line(s,(86,77,61),chest_point(12*side,-10),chest_point(12*side,-1),2)
            rect(s,(168,141,94),(*chest_point(12*side,-6),z,z))
        poly(s,(204,160,90),[chest_point(5,-7),chest_point(8,-8.5),
                             chest_point(8,-4.5),chest_point(5,-3)])
        rect(s,(76,57,43),(*chest_point(6,-6),z,z))
        if w.furniture['complete']:
            bx,by=block((8,2),(168,125,72),23)
            for yy in (-16,-9,-2):
                line(s,(104,71,45),(bx,by+yy*z),(bx+12*z,by+(yy-6)*z))
                rect(s,(230,192,110),(bx+5*z,by+(yy-4)*z,2*z,z))
            line(s,(225,182,108),(bx,by-18*z),(bx,by+3*z))
        def foot(cell):
            x,y=self.iso(cell,w)
            return x,y+9*z

        actors=[a for a in w.agents if w.inside(a)]
        cells = w.cells()
        items = [(foot(cells[name]), 'chair', name.startswith('chair'))
                 for name in ('chair0','chair1','warm0','warm1')]
        items.extend((foot(app.place(a)['cell']), 'actor', a) for a in actors)
        items.extend((foot(p['place']['cell']), 'pet', p)
                     for p in w.pets if p['place']['zone']=='cabin')

        corners = [foot(cell) for cell in ((2.55,1.6),(4.55,1.6),(4.55,2.6),(2.55,2.6))]
        left, front, right = corners[3], corners[2], corners[1]

        def in_front_of_table(x, y):
            # Project the near perimeter at this x and compare it with the moving foot.
            edge_x = max(left[0], min(x, right[0]))
            edge_y = front[1] - abs(edge_x - front[0])/2
            return y >= edge_y

        def draw_item(item):
            (x,y),kind,data=item
            if kind == 'chair':
                draw_room_chair(s,x,y,z,data)
            elif kind == 'pet':
                spr=scale(pet_art(data['kind'],data['pose'],int(app.anim*3)%2,data['id']),z*.5)
                s.blit(spr,(round(x-spr.get_width()/2),round(y-spr.get_height())))
            else:
                act=data.action or {}
                moving=tuple(data.place['cell'])!=tuple(act.get('target',data.place['cell']))
                pose='move' if moving else {'rest':'rest','eat':'eat','sleep':'sleep','cook':'cook','craft':'build'}.get(act.get('kind'),'idle')
                self.actor(app,data,(x,y),pose,'up' if pose=='cook' else 'down',z)

        layers = ([], [])
        for item in sorted(items, key=lambda item: item[0][1]):
            layers[in_front_of_table(*item[0])].append(item)
        for item in layers[0]:
            draw_item(item)
        self.draw_room_table(s,w,corners,z,int(app.anim*9)%12)
        for item in layers[1]:
            draw_item(item)
        if w.night():
            s.fill((176,174,195), special_flags=pygame.BLEND_RGB_MULT)
            if w.fire['lit']:
                px,py=self.iso((0,1.5),w)
                warm_light(s,px+23*z,py+16*z,63*z,35*z,.64)
                warm_light(s,px-11*z,py-3*z,41*z,25*z,.43)
            if 'lamp' in w.decorations:
                px,py=self.iso(DECORATIONS['lamp']['cell'],w)
                warm_light(s,px+5*z,py+3*z,47*z,31*z,.37)
        # Cold reflections stay visible through the warm room lighting.
        snow=(153,172,207) if w.night() else (230,239,232)
        for cell in ((2,0),(5,0)):
            if cell==DECORATIONS['bookshelf']['cell'] and 'bookshelf' in w.decorations:continue
            px,py=self.iso(cell,w)
            for dx,dy in ((5,-13),(9,-10),(7,-7)):
                rect(s,snow,(px+dx*z,py+dy*z,z,z))
        app.text(w.house['name']+' ／ 屋根なし室内',14,46,14,CREAM)
        names='・'.join(('ハル','アオ')[a.id] for a in actors) or 'いまは留守です'
        app.text('室内：'+names,14,65,10,CREAM)

    def draw_room_table(self,s,w,corners,z,frame=0):
        sprite, origin = room_table(tuple(corners),z)
        s.blit(sprite,origin)
        portions=min(2,w.servings+sum(bool((a.action or {}).get('paid')) for a in w.agents
                                      if (a.action or {}).get('kind')=='eat'))
        for i in range(2):
            x,y=self.iso((3+i,2.24),w)
            pygame.draw.ellipse(s,(149,102,67),(round(x-5*z),round(y-10*z),round(11*z),round(6*z)))
            pygame.draw.ellipse(s,(231,220,186),(round(x-5*z),round(y-11*z),round(10*z),round(5*z)))
            pygame.draw.ellipse(s,(139,160,147),(round(x-4*z),round(y-10*z),round(8*z),round(3*z)),1)
            line(s,(193,190,161),(x+6*z,y-8*z),(x+9*z,y-10*z))
            rect(s,(225,221,192),(x+8*z,y-11*z,2*z,z))
            if i<portions:
                pygame.draw.ellipse(s,(157,84,52),(round(x-3*z),round(y-10*z),round(5*z),round(3*z)))
                rect(s,(218,153,89),(x-2*z,y-10*z,2*z,z))
                rect(s,(104,126,75),(x+z,y-9*z,2*z,z))
                steam = scale(stew_steam((frame + i*3)%12),z)
                s.blit(steam,(round(x-steam.get_width()/2),round(y-10*z-steam.get_height())))
