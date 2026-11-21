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


@lru_cache(maxsize=24)
def pet_art(kind,pose,frame=0,variant=0):
    s=surface((32,26));cat=kind=='cat'
    color=(194,150,100) if not cat else (201,158,115) if variant==1 else (141,145,151)
    dark=shade(color,-44);light=shade(color,26)
    if cat and variant==2 and pose!='walk':
        rect(s,(146,108,97),(1,14,30,12));rect(s,(216,174,139),(2,13,28,10))
        rect(s,(240,208,164),(5,14,21,1))
    pygame.draw.ellipse(s,(70,61,49,45),(3,20,27,5))
    if pose=='walk':
        rect(s,dark,(6,17+frame%2,4,6));rect(s,dark,(23,18-frame%2,3,5))
        pygame.draw.ellipse(s,color,(6,10,22,11));rect(s,color,(3,9,4,10))
    else:
        pygame.draw.ellipse(s,dark,(4,8,26,16));pygame.draw.ellipse(s,color,(5,7,24,15))
        pygame.draw.arc(s,light,(8,10,20,12),3.1,6.1,3)
    pygame.draw.ellipse(s,color,(3,6,16,14))
    if cat:
        poly(s,dark,[(3,12),(4,1),(10,7)]);poly(s,dark,[(12,7),(18,1),(18,13)])
        poly(s,(219,163,150),[(5,7),(5,4),(8,7)]);poly(s,(219,163,150),[(14,7),(17,4),(17,8)])
        rect(s,(100,78,70),(11,14,2,1))
    else:
        rect(s,dark,(2,7,5,10));rect(s,dark,(16,7,4,10));rect(s,light,(8,12,8,5))
        rect(s,(80,64,56),(11,12,3,2));rect(s,(141,91,75),(9,18,9,2))
    for x in (7,14):
        rect(s,(74,62,55),(x,11,2,1 if pose!='walk' else 2))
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
