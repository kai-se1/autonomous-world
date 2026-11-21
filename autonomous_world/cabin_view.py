"""Always-visible cutaway interiors on the outdoor map. Rendering only."""
from functools import lru_cache
import pygame
from . import cabin_layout as L
from .pixelart import surface,rect,poly,person,shade
from .hearth_view import sleeper,pet_art

ROOF_ALPHA=14

@lru_cache(maxsize=4)
def room(frame=0,lit=True):
    s=surface((512,448));s.fill((170,123,81))
    for y in range(0,448,16):
        pygame.draw.line(s,(156,111,72),(0,y),(511,y))
        for x in range((y%32)*2,512,64):pygame.draw.line(s,(161,114,74),(x,y),(x,y+15))
    # Low perimeter: no full-height foreground walls.
    for box in ((0,0,512,9),(0,0,8,448),(504,0,8,448),(0,440,247,8),(280,440,232,8)):
        rect(s,(101,73,52),box)
    rect(s,(225,188,131),(5,5,502,3))
    rect(s,(112,78,63),(171,133,193,148));rect(s,(193,135,106),(176,138,183,138))
    rect(s,(215,171,125),(180,142,175,130));rect(s,(188,128,100),(185,147,165,120))
    if lit:
        pygame.draw.ellipse(s,(200,149,91),(170,38,196,112))
    rect(s,(111,88,73),(220,12,102,70));rect(s,(174,148,114),(225,16,92,62))
    rect(s,(57,47,42),(236,35,70,41));rect(s,(131,86,51),(237,69,68,7))
    if lit:
        poly(s,(229,140,65),[(244,70),(249,49),(259,61),(268,35+frame*5),(280,63),(290,47),(300,72)])
        poly(s,(255,211,117),[(253,72),(266,51),(274,69),(287,58),(292,73)])
    rect(s,(222,193,146),(217,80,109,6))
    # Compact kitchen, work spot is directly below the pot.
    rect(s,(102,80,60),(350,81,105,40));rect(s,(203,173,119),(353,82,99,10))
    rect(s,(143,104,66),(354,94,95,25))
    for x in (359,405):rect(s,(192,149,91),(x,98,36,18))
    rect(s,(71,72,65),(389,91,32,25));pygame.draw.ellipse(s,(93,101,92),(386,87,38,12))
    pygame.draw.ellipse(s,(178,113,70),(390,89,30,7));rect(s,(155,159,138),(388,87,34,2))
    # A small sofa, cushions and dining benches share the same central places.
    for i,(x,y) in enumerate(L.SEATS):
        xx,yy=int((x+.5)*32),int((y+.78)*32)
        if i<2:
            rect(s,(78,100,72),(xx-18,yy-29,36,34));rect(s,(125,150,106),(xx-16,yy-31,32,29))
        else:
            pygame.draw.ellipse(s,(111,82,66),(xx-17,yy-7,34,13))
            pygame.draw.ellipse(s,(203,162,119),(xx-16,yy-10,32,12))
    # Actual impassable table cells are defined in cabin_layout, not inferred here.
    rect(s,(103,72,49),(188,185,169,39));rect(s,(192,145,88),(186,181,173,34))
    rect(s,(224,178,111),(190,183,165,3));rect(s,(173,126,76),(190,210,165,4))
    for i,(x,y) in enumerate(L.BEDS):
        xx,yy=int((x+.5)*32),int((y+.78)*32)
        rect(s,(99,76,59),(xx-23,yy-43,46,53));rect(s,(222,200,157),(xx-21,yy-44,42,51))
        rect(s,(249,230,189),(xx-17,yy-43,34,16))
        quilt=((151,160,129),(181,132,112),(132,160,151))[i%3]
        rect(s,quilt,(xx-20,yy-24,40,31));rect(s,shade(quilt,24),(xx-19,yy-22,38,4))
    # Roof, ridge snow and shingles are all faint. Opaque floor/fixtures above
    # are never given surface alpha; actors are drawn AFTER this layer.
    roof=surface(s.get_size())
    poly(roof,(128,96,83,ROOF_ALPHA),[(0,24),(256,0),(511,24),(511,435),(0,435)])
    for x in range(32,512,64):pygame.draw.line(roof,(105,87,79,ROOF_ALPHA),(x,12),(x,435),1)
    pygame.draw.line(roof,(239,242,230,ROOF_ALPHA),(8,12),(503,12),4)
    s.blit(roof,(0,0))
    return s

@lru_cache(maxsize=320)
def resident(agent_id,phase,direction,frame):
    if phase=='sleep':return sleeper(agent_id,frame%2)
    if phase=='room_meal':
        s=person(agent_id,'rest','down',frame,'happy').copy()
        pygame.draw.ellipse(s,(235,213,170),(17,32,13,7));pygame.draw.ellipse(s,(159,100,65),(19,32,9,3))
        pygame.draw.line(s,(183,179,147),(26,30),(25,22+frame%2*3),2)
        return s
    return person(agent_id,'move' if phase=='room_walk' else 'cook' if phase=='cook' else 'rest',direction,frame,'sleepy' if phase=='doze' else 'happy')

def draw(app):
    w,camera=app.world,app.camera;h=w.hearth;lens=camera.lens
    if not lens:return
    screen=app.screen;art=app.renderer.art;z=camera.zoom;view=app.viewport
    px,py=camera.project_display((lens.cx-8,lens.cy-7))
    origin=round(px)+view.x,round(py)+view.y
    box=pygame.Rect(*origin,16*z,14*z)
    if not box.colliderect(view):return
    frame=int(app.animation_time*2)%2
    sprite=art.scale(('cabin-room',frame,w.cabin.fire['lit']),room(frame,w.cabin.fire['lit']),z)
    screen.blit(sprite,origin)
    main=w.cabin.main(w)
    app.renderer.building_boxes[main['id']]=box
    actors=[a for a in w.agents if h.inside(a)]
    for a in sorted(actors,key=lambda b:h.record(b)['pos'][1]):
        r=h.record(a);t=app.alpha
        pos=(r['previous'][0]*(1-t)+r['pos'][0]*t,r['previous'][1]*(1-t)+r['pos'][1]*t)
        x,y=camera.project_display(lens.indoor(pos));foot=(round(x)+view.x,round(y)+view.y)
        elapsed=w.tick-r['entered']+t
        if elapsed<3:
            ox,oy=camera.project((a.pos[0]+.5,a.pos[1]+.78));blend=max(0,elapsed/3)
            foot=(round((ox+view.x)*(1-blend)+foot[0]*blend),round((oy+view.y)*(1-blend)+foot[1]*blend))
        phase=r['phase'];f=int(app.animation_time*(6 if phase in ('cook','room_walk','room_meal') else 1))%4
        dx,dy=r['pos'][0]-r['previous'][0],r['pos'][1]-r['previous'][1]
        direction='up' if phase=='cook' else 'right' if dx>0 else 'left' if dx<0 else 'up' if dy<0 else 'down'
        source=resident(a.id,phase,direction if phase=='room_walk' else 'up' if phase=='cook' else 'down',f)
        sprite=art.scale(('cabin-resident',a.id%10,phase,direction,f),source,z)
        hit=pygame.Rect(foot[0]-z//2,foot[1]-round(1.5*z),z,round(1.5*z))
        if not hit.colliderect(view):continue
        if a.id==app.selected:pygame.draw.ellipse(screen,(250,216,130),(foot[0]-z//2,foot[1]-5,z,10),2)
        screen.blit(sprite,hit)
        app.renderer.anchors[a.id]=(foot[0],hit.top,phase);app.renderer.hitboxes[a.id]=hit
        if phase in ('sleep','doze'):
            app.text('z',hit.right-2,hit.y+8-int(app.animation_time+a.id)%3*3,13,(226,204,165))
    for pet in h.pets:
        t=app.alpha;pos=tuple(pet['previous'][i]*(1-t)+pet['pos'][i]*t for i in (0,1))
        x,y=camera.project_display(lens.indoor(pos))
        source=pet_art(pet['kind'],pet['pose'],int(app.animation_time*3)%2,pet['id'])
        sprite=art.scale(('cabin-pet',pet['kind'],pet['pose'],int(app.animation_time*3)%2,pet['id']),source,z)
        screen.blit(sprite,(round(x)+view.x-sprite.get_width()//2,round(y)+view.y-sprite.get_height()))
    # Steam exists only while the paid batch is actually being cooked.
    if w.cabin.kitchen['batch']:
        for i in range(2):
            x,y=camera.project_display(lens.indoor((11.9+i*.25,2.7-(app.animation_time*.35+i*.2)% .7)))
            pygame.draw.circle(screen,(227,214,186),(round(x)+view.x,round(y)+view.y),max(1,z//20),1)
