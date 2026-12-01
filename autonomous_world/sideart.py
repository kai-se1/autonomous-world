"""Original layered pixel art, side-view camera and roofless isometric interior."""
from functools import lru_cache
import math
import pygame
from .sideworld import DECORATIONS
from .landscape_art import earth_tile, ravine_water, shade, snow_bank, tree, tributary
from .pixelart import person
from .room_art import room_backdrop
from .hearth_view import pet_art,sleeper
from .cabin_view import resident as meal_sprite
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
        rect(surface,(93,61,43),(3,4,24,33))
        rect(surface,(178,129,77),(5,6,20,29))
        for y in (14,23,32):
            line(surface,(91,60,43),(5,y),(25,y),2)
        for i,color in enumerate(((135,74,61),(91,125,104),(213,175,94),(112,107,151))):
            rect(surface,color,(6+i*5,7,4,7))
            rect(surface,color,(6+i*5,16,4,6))
    elif kind=='lamp':
        rect(surface,(81,61,44),(13,17,4,19))
        rect(surface,(124,89,55),(8,35,14,3))
        poly(surface,(245,194,99),[(7,7),(23,7),(27,18),(3,18)])
        line(surface,(255,226,156),(8,9),(22,9),2)
    elif kind=='plant':
        rect(surface,(149,90,61),(9,28,12,9))
        poly(surface,(79,128,85),[(15,28),(4,18),(9,10),(14,18),(18,6),(25,13),(19,25)])
        line(surface,(137,170,102),(15,28),(17,12),2)
    elif kind=='painting':
        rect(surface,(76,49,37),(3,17,24,18))
        rect(surface,(208,166,102),(4,18,22,16))
        rect(surface,(153,189,188),(7,21,16,10))
        rect(surface,(246,216,137),(17,22,3,3))
        poly(surface,(78,108,88),[(7,31),(12,23),(17,29),(20,26),(23,31)])
    elif kind=='clock':
        poly(surface,(86,54,42),[(5,36),(5,20),(10,14),(20,14),(25,20),(25,36)])
        pygame.draw.ellipse(surface,(237,207,147),(8,18,14,13))
        line(surface,INK,(15,20),(15,24))
        line(surface,INK,(15,24),(19,25))
        rect(surface,(161,104,65),(3,35,24,3))
    elif kind=='chest':
        poly(surface,(109,67,47),[(2,24),(13,29),(28,22),(28,30),(13,38),(2,32)])
        poly(surface,(193,135,76),[(2,24),(17,16),(28,22),(13,30)])
        line(surface,(223,173,96),(3,24),(13,29))
        line(surface,(73,51,39),(13,30),(13,37))
        rect(surface,(229,191,111),(18,29,4,3))
    elif kind=='candle':
        rect(surface,(117,78,46),(13,26,4,10))
        rect(surface,(186,137,68),(8,35,14,3))
        rect(surface,(224,173,91),(9,25,12,3))
        rect(surface,(244,224,174),(12,16,6,9))
        poly(surface,(251,179,79),[(15,8),(18,13),(16,16),(13,15)])
        rect(surface,(255,230,150),(15,12,2,3))
    elif kind=='weaving':
        line(surface,(91,57,41),(3,20),(27,8),2)
        poly(surface,(162,97,83),[(5,20),(25,10),(25,28),(5,38)])
        for y in (24,32):
            line(surface,(233,191,129),(5,y),(25,y-10),2)
        poly(surface,(109,140,125),[(10,28),(15,20),(20,23),(15,31)])
        for x in (6,10,14,18,22):
            y=40-x//2
            line(surface,(220,175,125),(x,y),(x,y+2))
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


def draw_room_chair(s, x, y, z):
    def points(coords):
        return [(x + dx*z, y + dy*z) for dx, dy in coords]

    feet = [(-9, 0), (0, -4.5), (9, 0), (0, 4.5)]
    for fx, fy in points(feet):
        shadow(s, fx, fy, 7*z, 4*z)
        line(s, (88, 59, 43), (fx, fy), (fx, fy - 9*z), max(1, round(2*z)))
    poly(s, (89, 68, 47), points([(-10,-9),(0,-14),(10,-9),(10,-6),(0,-1),(-10,-6)]))
    poly(s, (138, 150, 98), points([(-10,-9),(0,-14),(10,-9),(0,-4)]))
    line(s, (199, 184, 117), *points([(-9,-9),(0,-5)]))
    for dx, dy in feet[:2]:
        line(s, (103, 69, 46), *points([(dx,dy-8),(dx,dy-19)]), max(1, round(2*z)))
    poly(s, (157, 113, 66), points([(-10,-19),(1,-24),(1,-20),(-10,-15)]))
    line(s, (199, 150, 87), *points([(-10,-19),(1,-24)]))


def draw_room_hearth(s, x, y, z, lit, frame):
    # Local u runs along the left wall. Depth projects toward the room.
    def points(coords):
        return [(x + (u + d)*z, y + ((d - u)/2 - h)*z) for u, d, h in coords]

    def face(color, coords):
        poly(s, color, points(coords))

    shadow(s,x+12*z,y+8*z,45*z,18*z)
    face((99, 85, 72), [(-15,0,0),(-15,21,0),(-15,21,3),(-15,0,3)])
    face((131, 113, 93), [(-15,21,0),(15,21,0),(15,21,3),(-15,21,3)])
    face((179, 156, 124), [(-15,0,3),(-15,21,3),(15,21,3),(15,0,3)])
    face((109, 99, 86), [(-13,0,3),(-13,12,3),(-13,12,25),(-13,0,25)])
    for h in (9,16,23):
        line(s, (82,73,65), *points([(-13,0,h),(-13,12,h)]))
    face((156, 141, 116), [(-13,12,3),(13,12,3),(13,12,25),(-13,12,25)])
    face((47, 39, 38), [(-9,12,3),(9,12,3),(9,12,15),(6,12,19),(-6,12,19),(-9,12,15)])
    face((82, 57, 46), [(-9,12,3),(-5,10,5),(6,10,5),(9,12,3)])
    for h in (8,14,21):
        spans = ((-13,-9),(9,13)) if h < 21 else ((-13,13),)
        for left, right in spans:
            line(s, (112,100,86), *points([(left,12,h),(right,12,h)]))
    line(s, (209,183,141), *points([(-12,20,3),(12,20,3)]))
    if lit:
        line(s, (130, 75, 49), *points([(-6,12,5),(6,12,5)]), max(1,round(2*z)))
        face((207, 117, 56), [(-6,12,5),(-5,12,10),(-2,12,8),
                             (0,12,14+frame%2),(3,12,8),(5,12,10),(6,12,5)])
        face((241, 173, 85), [(-3,12,5),(0,12,10),(3,12,5)])
    face((193, 174, 139), [(-14,-1,26),(-14,13,26),(14,13,26),(14,-1,26)])
    line(s, (119,106,87), *points([(-14,13,24),(14,13,24)]), max(1,round(2*z)))


class Scene:
    def __init__(self):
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
            points=[(0,400)]
            for x in range(-20,661,12):
                points.append((x,ridge(x)))
            points.append((660,400))
            c=color(day,night)
            poly(s,c,points)
            pygame.draw.lines(s,mix(c,(197,211,211),.20),False,
                              [(x,round(y)) for x,y in points[1:-1]])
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
            self.terrain_image=s;self.terrain_key=key;s=target
        s.blit(self.terrain_image,(0,0))
        ravine_water(s, self.project, w.surface(94), z, time, light / 12)
        for x in range(max(92,left),min(108,right)):
            px,py=self.project(x,w.surface(x))
            rect(s,(102,71,49),(px,py,17*z,5*z));rect(s,(188,147,87),(px,py,15*z,2*z))
            if x%3==2:
                rect(s,(89,65,49),(px,py-14*z,2*z,16*z))
            line(s,(161,124,77),(px,py-11*z),(px+16*z,py-11*z),max(1,round(z)))
        ambient=color((255,255,255),(140,162,201))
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
        if kind == 'sleep':
            source = sleeper(a.id, frame%2)
        elif kind == 'eat':
            source = meal_sprite(a.id, 'room_meal', 'down', frame)
        else:
            source = person(a.id, kind, direction, frame, expression, blink)
        spr=scale(source,z*.5);hit=pygame.Rect(round(foot[0]-spr.get_width()/2),round(foot[1]-spr.get_height()),*spr.get_size())
        if not hit.colliderect(app.canvas.get_rect()):return
        shadow(app.canvas,*foot,26*z,9*z)
        shadow(app.canvas,*foot,13*z,4*z)
        if a.id==app.selected:pygame.draw.ellipse(app.canvas,(248,215,119),(round(foot[0]-9*z),round(foot[1]-3*z),round(18*z),round(5*z)),1)
        app.canvas.blit(spr,hit);self.hits[a.id]=hit
        if a.id==app.selected:app.text(('ハル','アオ')[a.id],hit.x,hit.y-13,10)
    def draw_room_background(self, w):
        z = self.zoom
        key = (z, w.house['width'], w.night(), w.fire['lit'], tuple(w.decorations))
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

        if w.fire['lit']:
            px,py=self.iso((0,1),w)
            warm_light(s,px-19*z,py+3*z,28*z,14*z,.52)
            warm_light(s,px+26*z,py+25*z,72*z,34*z,.72)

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
            else:
                sprite=scale(decoration_art(kind),z*.7)
                if item.get('wall'):
                    px+=(-9 if item['cell'][0]==0 else 9)*z
                    py-=3*z
                elif kind == 'bookshelf':
                    px += 2*z
                    py += 7*z
                    shadow(s,px,py-1*z,20*z,5*z)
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
        px,py=self.iso((0,1),w)
        draw_room_hearth(s,px,py,z,w.fire['lit'],int(app.anim*4))
        for i in range(2):
            cell=(1+i,4);bx,by=block(cell,((138,157,113),(113,153,157))[i],5)
            blanket = ((138,157,113),(113,153,157))[i]
            for offset in (-5, 0, 5):
                line(s, shade(blanket, 29), (bx+offset*z, by+(offset*.5-1)*z),
                     (bx+(offset+6)*z, by+(offset*.5-4)*z))
            line(s, (96, 70, 51), (bx-12*z, by+z), (bx, by+7*z), 2)
            line(s, (145, 98, 61), (bx, by+7*z), (bx+13*z, by), 2)
            poly(s,(244,222,180),[(bx-9*z,by-9*z),(bx,by-14*z),(bx+8*z,by-10*z),(bx,by-5*z)])
        px,py=block((6,1),(152,144,113),18)
        pygame.draw.ellipse(s,(58,67,62),(round(px-10*z),round(py-24*z),round(20*z),round(11*z)))
        pygame.draw.ellipse(s,(172,111,68),(round(px-7*z),round(py-22*z),round(14*z),round(5*z)))
        if w.kitchen['paid']:
            for i in range(2):
                rect(s,(213,209,179),(px+(i*5-3)*z,py-(27+(app.anim*6+i*7)%10)*z,2*z,3*z))
        bx,by=block((6,5),(145,105,66),12)
        for yy in (-8,-3):
            line(s,(91,63,45),(bx,by+yy*z),(bx+12*z,by+(yy-6)*z))
            rect(s,(221,186,102),(bx+5*z,by+(yy-4)*z,2*z,z))
        line(s,(203,164,103),(bx-11*z,by-12*z),(bx,by-7*z))
        rect(s,(104,82,59),(bx-4*z,by-19*z,6*z,3*z))
        if w.furniture['complete']:
            bx,by=block((8,2),(168,125,72),23)
            for yy in (-16,-9,-2):
                line(s,(104,71,45),(bx,by+yy*z),(bx+12*z,by+(yy-6)*z))
                rect(s,(230,192,110),(bx+5*z,by+(yy-4)*z,2*z,z))
            line(s,(225,182,108),(bx,by-18*z),(bx,by+3*z))
        def foot(cell):
            x,y=self.iso(cell,w)
            return x,y+12*z

        actors=[a for a in w.agents if w.inside(a)]
        items = [(foot(app.place(a)['cell']), 'actor', a) for a in actors]
        items.extend((foot(p['place']['cell']), 'pet', p)
                     for p in w.pets if p['place']['zone']=='cabin')
        items.extend((foot(cell), 'chair', None) for cell in ((3,3),(4,3),(2,2),(1,2)))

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
                draw_room_chair(s,x,y,z)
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
        self.draw_room_table(s,w,corners,z)
        for item in layers[1]:
            draw_item(item)
        if w.night():
            s.fill((171,172,200),special_flags=pygame.BLEND_RGB_MULT)
        if 'lamp' in w.decorations:
            px,py=self.iso(DECORATIONS['lamp']['cell'],w)
            warm_light(s,px-7*z,py+2*z,126*z,92*z,.95)
            warm_light(s,px,py-20*z,66*z,69*z,1.45)
        if 'lamp' in w.decorations:
            for i in range(10):
                age = (app.anim * (.12 + i % 3 * .02) + i / 10) % 1
                x = 263 + i * 12 + math.sin(age * 7 + i) * 9
                y = 175 + (i * 13) % 69 - age * 25
                rect(s, mix((110, 83, 59), (207, 159, 93), math.sin(age * math.pi)), (x, y, 1, 1))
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

    def draw_room_table(self,s,w,corners,z):
        for x,y in corners:
            shadow(s,x,y,8*z,4*z)
            line(s,(100,66,44),(x,y-15*z),(x,y),max(1,round(3*z)))
            line(s,(154,104,59),(x,y-12*z),(x,y-z))
        top=[(x,y-18*z) for x,y in corners]
        bottom=[(x,y-14*z) for x,y in corners]
        for i,j,color in ((3,2,(125,83,49)),(2,1,(153,105,60))):
            poly(s,color,[top[i],top[j],bottom[j],bottom[i]])
        poly(s,(199,153,92),top)
        for y in (1.85,2.1,2.35):
            p1=self.iso((2.6,y),w);p2=self.iso((4.5,y),w)
            line(s,(163,114,66),(p1[0],p1[1]-6*z),(p2[0],p2[1]-6*z))
        line(s,(217,175,111),top[3],top[2])
        portions=min(2,w.servings+sum(bool((a.action or {}).get('paid')) for a in w.agents
                                      if (a.action or {}).get('kind')=='eat'))
        for i in range(2):
            x,y=self.iso((3+i,2.15),w)
            pygame.draw.ellipse(s,(225,211,171),(round(x-5*z),round(y-9*z),round(10*z),round(5*z)))
            if i<portions:
                pygame.draw.ellipse(s,(169,103,60),(round(x-3*z),round(y-8*z),round(6*z),round(3*z)))
