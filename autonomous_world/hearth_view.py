"""Original cached pixel-art lounge and pets; reads simulation state only."""
from functools import lru_cache
import math
import pygame
from .hearth import SEATS,BEDS
from .pixelart import person,rect,poly,surface,shade
from .presentation import appearance,name


@lru_cache(maxsize=4)
def room_art(frame=0):
    s=surface((640,576));s.fill((72,55,48))
    rect(s,(190,140,91),(24,22,592,530))
    rect(s,(233,207,160),(30,28,580,78))
    rect(s,(128,87,57),(30,101,580,8))
    rect(s,(174,125,79),(30,109,580,433))
    for y in range(110,540,16):
        pygame.draw.line(s,(155,109,69),(30,y),(609,y))
        for x in range(30+(32 if y%32 else 0),610,64):
            pygame.draw.line(s,(164,116,74),(x,y),(x,y+15))
    # Calm stepped pools of lamplight, drawn behind every actor.
    for radius,color in ((168,(185,133,82)),(132,(194,140,84)),(94,(201,146,87))):
        pygame.draw.ellipse(s,color,(336-radius,100,2*radius,2*radius))
    # A broad wool rug around the seating group.
    rect(s,(108,74,66),(150,145,345,182));rect(s,(193,131,103),(155,150,335,172))
    rect(s,(218,176,126),(161,156,323,160),)
    rect(s,(180,111,91),(167,162,311,148));rect(s,(192,130,104),(176,171,293,130))
    for x in range(182,468,28):
        rect(s,(216,168,122),(x,163,5,4));rect(s,(216,168,122),(x,304,5,4))
    # Fireplace, stone surround, chimney and original two-frame flame.
    rect(s,(112,91,76),(280,20,112,90));rect(s,(174,149,117),(285,22,102,82))
    for y in range(27,97,16):
        pygame.draw.line(s,(137,115,92),(286,y),(386,y),2)
    rect(s,(87,65,55),(297,52,78,53));rect(s,(52,43,41),(303,57,66,45))
    rect(s,(133,90,56),(305,94,64,8))
    poly(s,(226,136,67),[(312,94),(309,80),(320,86),(326,63+frame*5),(337,83),(347,70-frame*3),(360,94)])
    poly(s,(255,207,106),[(320,95),(329,77+frame*4),(336,91),(348,80),(352,96)])
    rect(s,(218,189,141),(275,104,122,7))
    # Two windows, the cold blue outdoors stays outside this warm room.
    for x in (95,475):
        rect(s,(112,80,57),(x-4,35,66,55));rect(s,(116,150,168),(x,39,58,47))
        rect(s,(186,203,195),(x+7,49,3,3));rect(s,(186,203,195),(x+40,70,2,2))
        rect(s,(223,193,143),(x+27,39,4,47));rect(s,(223,193,143),(x,60,58,3))
        rect(s,(151,112,93),(x-9,32,12,64));rect(s,(151,112,93),(x+55,32,12,64))
    # Cushioned sofas: the simulation reserves the individual sitting positions.
    for i,(x,y) in enumerate(SEATS):
        xx,yy=round((x+.5)*32),round((y+.78)*32)
        color=(113,139,103) if i<5 else (184,145,109)
        if i<5:
            rect(s,(83,98,77),(xx-28,yy-29,56,37));rect(s,color,(xx-25,yy-32,50,32))
            rect(s,(148,163,119),(xx-22,yy-27,44,13));rect(s,(128,148,106),(xx-22,yy-10,44,15))
        else:
            pygame.draw.ellipse(s,(111,82,66),(xx-25,yy-10,50,21))
            pygame.draw.ellipse(s,color,(xx-23,yy-13,46,20))
            rect(s,(214,179,129),(xx-13,yy-11,26,2))
    # Futons in one open, shared sleeping area, not separate private cells.
    rect(s,(144,103,76),(78,348,500,161));rect(s,(192,159,112),(82,352,492,153))
    for i,(x,y) in enumerate(BEDS):
        xx,yy=round((x+.5)*32),round((y+.78)*32)
        rect(s,(109,83,67),(xx-25,yy-42,50,55));rect(s,(232,209,169),(xx-23,yy-44,46,54))
        rect(s,(250,231,192),(xx-19,yy-43,38,17))
        quilt=((162,158,127),(185,133,111),(130,160,151))[i%3]
        rect(s,quilt,(xx-22,yy-24,44,33));rect(s,shade(quilt,25),(xx-21,yy-22,42,5))
        rect(s,shade(quilt,-18),(xx-18,yy+3,36,2))
    # Open doorway is also the actual entry/exit tile.
    rect(s,(88,64,49),(307,530,58,22));rect(s,(206,163,102),(310,530,52,8))
    return s


@lru_cache(maxsize=80)
def sleeper(agent_id,frame):
    s=surface((32,48))
    base=person(agent_id,'idle','down',0,'sleepy')
    s.blit(base,(0,0),(0,0,32,25))
    color=appearance(agent_id).shirt
    rect(s,shade(color,20),(5,23,23,23));rect(s,shade(color,45),(5,23,23,4))
    rect(s,shade(color,-10),(7,43,19,2))
    # One-pixel breathing motion stays within the sleeping silhouette.
    if frame%2:rect(s,shade(color,30),(8,27,16,1))
    return s


@lru_cache(maxsize=32)
def pet_art(kind, pose, frame=0, variant=0):
    s = surface((32, 26))
    cat = kind == 'cat'
    walking = pose == 'walk'
    frame %= 2
    color = ((218, 154, 104) if variant == 1 else (158, 161, 178)) if cat else (206, 151, 103)
    outline = (89, 63, 59) if not cat or variant == 1 else (73, 70, 89)
    shade_fur = shade(color, -29)
    cream = (249, 222, 181) if not cat or variant == 1 else (229, 225, 225)
    ellipse = pygame.draw.ellipse
    pygame.draw.ellipse(s, (70, 61, 49, 55), (2, 21, 28, 5))
    if cat and variant == 2 and not walking:
        ellipse(s, (146, 108, 97), (1, 16, 31, 10))
        ellipse(s, (216, 174, 139), (2, 15, 29, 9))

    if walking:
        # Tail tips move on alternate steps and the paws swap heights.
        tip = 5 + 2*frame if cat else 9 + 3*frame
        tail = [(24, 15), (28, 12), (29, tip)]
        pygame.draw.lines(s, outline, False, tail, 5)
        pygame.draw.lines(s, shade_fur, False, tail, 3)
        pygame.draw.circle(s, shade_fur, tail[-1], 1)
        for x, y in ((9, 18+frame), (22, 19-frame)):
            ellipse(s, outline, (x, y, 6, 6))
            rect(s, cream, (x+1, y+3, 4, 2))

    top = 9 if walking else 10-frame
    ellipse(s, outline, (6, top, 23, 24-top))
    ellipse(s, color, (7, top+1, 21, 22-top))
    ellipse(s, shade(color, 18), (14, top+2, 11, 4))
    if not walking:
        # Curled tails wrap around the front of the sleeping body.
        tail = [(26, 15), (27, 19), (24, 21), (19-frame, 21)]
        pygame.draw.lines(s, outline, False, tail, 5)
        pygame.draw.lines(s, shade_fur, False, tail, 3)
        pygame.draw.circle(s, cream, tail[-1], 2)

    y = (5-frame) if walking else 8
    if cat:
        poly(s, outline, [(3, y+8), (3, y-4), (10, y+1), (14, y+1),
                          (20, y-4), (21, y+10)])
        poly(s, (228, 155, 154), [(4, y+3), (4, y-1), (8, y+2)])
        poly(s, (228, 155, 154), [(16, y+2), (19, y-1), (19, y+4)])
    ellipse(s, outline, (3, y, 18, 16))
    ellipse(s, color, (4, y+1, 16, 14))
    if cat:
        for x, h in ((9, 2), (12, 3), (15, 2)):
            rect(s, shade_fur, (x, y+2, 1, h))
    else:
        for x, dy in ((1, 0), (17, 1)):
            ellipse(s, outline, (x, y+2+dy, 6, 11))
            ellipse(s, (153, 99, 76), (x+1, y+3+dy, 4, 8))
        ellipse(s, cream, (10, y+2, 4, 7))

    ellipse(s, cream, (7, y+9, 11, 5))
    for x in (8, 15):
        if walking or pose == 'lap':
            if cat:
                ellipse(s, (62, 54, 60), (x, y+5, 4, 5))
                rect(s, (184, 158, 94), (x+1, y+6, 2, 3))
                rect(s, (62, 54, 60), (x+2, y+6, 1, 2))
            else:
                ellipse(s, (53, 43, 49), (x, y+5, 4, 5))
                rect(s, (255, 247, 220), (x+1, y+5, 1, 2))
        else:
            pygame.draw.lines(s, outline, False, [(x, y+7), (x+1, y+8), (x+3, y+7)])
    rect(s, (165, 91, 106) if cat else outline, (11, y+10, 3, 2))
    if cat:
        for x in (4, 17):
            rect(s, outline, (x, y+11, 3, 1))
            rect(s, shade_fur, (x, y+13, 2, 1))
    elif walking:
        rect(s, (226, 128, 134), (12, y+13, 2, 2))
    return s


class HearthRenderer:
    def __init__(self):
        self.previous_anchors={}
        self.directions={}

    def draw(self,app):
        world,h=app.world,app.world.hearth
        z=max(16,min(44,app.viewport.width//21,app.viewport.height//19)//4*4)
        ox=app.viewport.x+(app.viewport.width-20*z)//2
        oy=app.viewport.y+(app.viewport.height-18*z)//2
        screen=app.screen
        old=screen.get_clip();screen.set_clip(app.viewport)
        screen.fill((79,62,53),app.viewport)
        art=app.renderer.art
        room=art.scale(('hearth-room',int(app.animation_time*2)%2),room_art(int(app.animation_time*2)%2),z)
        screen.blit(room,(ox,oy))
        app.renderer.anchors.clear();app.renderer.hitboxes.clear();app.renderer.building_boxes.clear()
        def position(r):
            t=app.alpha
            return (r['previous'][0]*(1-t)+r['pos'][0]*t+.5,r['previous'][1]*(1-t)+r['pos'][1]*t+.78)
        occupants=[a for a in world.agents if h.inside(a)]
        for a in sorted(occupants,key=lambda a:h.record(a)['pos'][1]):
            r=h.record(a);x,y=position(r);phase=r['phase']
            foot=(round(ox+x*z),round(oy+y*z))
            active='move' if phase=='room_walk' else 'rest'
            mood='sleepy' if phase in ('doze','sleep') else 'happy'
            frame=int(app.animation_time*(5 if active=='move' else 1))%4
            dx,dy=r['pos'][0]-r['previous'][0],r['pos'][1]-r['previous'][1]
            if dx or dy:self.directions[a.id]='right' if dx>0 else 'left' if dx<0 else 'up' if dy<0 else 'down'
            direction=self.directions.get(a.id,'down') if active=='move' else 'down'
            source=sleeper(a.id,frame%2) if phase=='sleep' else person(a.id,active,direction,frame,mood)
            sprite=art.scale(('hearth-person',a.id%10,phase,frame,direction),source,z)
            box=pygame.Rect(foot[0]-z//2,foot[1]-round(1.5*z),z,round(1.5*z))
            if a.id==app.selected:
                pygame.draw.ellipse(screen,(247,215,141),(foot[0]-z//2-3,foot[1]-6,z+6,12),2)
            screen.blit(sprite,box)
            app.renderer.anchors[a.id]=(foot[0],box.top,phase)
            app.renderer.hitboxes[a.id]=box
            if phase in ('doze','sleep'):
                # Gentle visible breath, with a quiet three-frame rise.
                rise=int(app.animation_time*1.2+a.id)%3
                app.text('z' if rise==0 else 'zz',box.right+2,box.y+12-rise*4,13,(233,215,174))
        for pet in h.pets:
            t=app.alpha;x=pet['previous'][0]*(1-t)+pet['pos'][0]*t+.5;y=pet['previous'][1]*(1-t)+pet['pos'][1]*t+.78
            source=pet_art(pet['kind'],pet['pose'],int(app.animation_time*3)%2,pet['id'])
            sprite=art.scale(('hearth-pet',pet['kind'],pet['pose'],int(app.animation_time*3)%2,pet['id']),source,z)
            xx,yy=round(ox+x*z),round(oy+y*z)
            screen.blit(sprite,(xx-sprite.get_width()//2,yy-sprite.get_height()))
        app.text('暖炉のある共有ラウンジ  /  犬1匹・猫2匹  /  '+str(len(occupants))+'人',ox+z,oy+3,15,(250,227,184))
        app.text('並べた布団の寝室',ox+3*z,oy+10*z+15,13,(247,222,180))
        screen.set_clip(old)
        return z
