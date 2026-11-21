"""Visible-only terrain, decor and Y-sorted residents. No collision changes."""
import pygame
from collections import OrderedDict
from .pixelart import Art
from .presentation import expression
from .construction import BUILDING_SPECS as BLUEPRINTS
from .building_art import structure, stage_for


def visual_hash(x,y,seed=0):
    return ((x*73856093) ^ (y*19349663) ^ (seed*83492791)) & 0xffffffff


def terrain_variant(x,y,seed):
    h = visual_hash(x,y,seed)
    if h%131 == 0:
        return 4
    if h%97 == 0:
        return 5
    return 3 if h%79 == 0 else visual_hash(x//7,y//7,seed)%3


class WorldRenderer:
    def __init__(self, world):
        self.art = Art()
        self.shore = {}
        for y in range(world.size):
            for x in range(world.size):
                if world.tiles[y][x] == 'water':
                    self.shore[x,y] = sum(bit for bit,p in ((1,(x,y-1)),(2,(x+1,y)),(4,(x,y+1)),(8,(x-1,y))) if 0 <= p[0] < world.size and 0 <= p[1] < world.size and world.tiles[p[1]][p[0]] != 'water')
        self.anchors = {}
        self.hitboxes = {}
        self.visible_tiles = 0
        self.ground_chunks = OrderedDict()
        self.overview_maps = {}
        self.overview_builds = 0
        self.building_boxes = {}

    def ground_chunk(self, world, cx, cy, zoom):
        key = (cx,cy,zoom)
        if key not in self.ground_chunks:
            s = pygame.Surface((8*zoom,8*zoom)).convert()
            s.fill((139,171,99))
            for y in range(cy*8,min(world.size,cy*8+8)):
                for x in range(cx*8,min(world.size,cx*8+8)):
                    variant = terrain_variant(x,y,world.seed)
                    terrain = world.tiles[y][x]
                    kind = 'water' if terrain == 'water' else 'rock' if terrain == 'rock' else 'grass'
                    pic = self.art.ground(kind,variant,self.shore.get((x,y),0),0,zoom)
                    s.blit(pic,((x-cx*8)*zoom,(y-cy*8)*zoom))
            self.ground_chunks[key] = s
            if len(self.ground_chunks) > 64:
                self.ground_chunks.popitem(last=False)
        else:
            self.ground_chunks.move_to_end(key)
        return self.ground_chunks[key]

    def draw_overview(self, screen, world, camera, observer, viewport, alpha, selected):
        """A cached atlas avoids drawing thousands of tiny animated objects."""
        if camera.zoom not in self.overview_maps:
            source = pygame.Surface((world.size,world.size)).convert()
            colors = dict(grass=(145,177,110),forest=(86,132,80),rock=(164,162,130),water=(87,157,173))
            for y,row in enumerate(world.tiles):
                for x,kind in enumerate(row):
                    source.set_at((x,y),colors[kind])
            self.overview_maps[camera.zoom] = pygame.transform.scale(source,(world.size*camera.zoom,world.size*camera.zoom))
            self.overview_builds += 1
        screen.fill((218,211,170),viewport)
        x,y = camera.project((0,0))
        origin = (round(x)+viewport.x,round(y)+viewport.y)
        screen.blit(self.overview_maps[camera.zoom],origin)
        self.anchors.clear()
        self.hitboxes.clear()
        self.visible_tiles = world.size**2
        self.building_boxes.clear()
        if world.village:
            for p in world.village.projects.values():
                px,py = camera.project(p['origin'])
                w,h = BLUEPRINTS[p['kind']]['size']
                box = pygame.Rect(round(px)+viewport.x,round(py)+viewport.y,w*camera.zoom,h*camera.zoom)
                pygame.draw.rect(screen,(137,86,56) if p['status']=='complete' else (229,186,86),box)
                pygame.draw.rect(screen,(94,72,48),box,1)
                self.building_boxes[p['id']] = box
        for a in sorted(world.agents,key=lambda a:a.id == selected):
            if world.hearth and world.hearth.inside(a):
                if not world.cabin:continue
                p=world.cabin.main(world);w,h=BLUEPRINTS[p['kind']]['size'];r=world.hearth.record(a)
                pos=(p['origin'][0]+r['pos'][0]/16*w,p['origin'][1]+r['pos'][1]/14*h)
            else:pos=observer.position(a,alpha)
            px,py = camera.project(pos)
            point = round(px)+viewport.x,round(py)+viewport.y
            pygame.draw.circle(screen,(77,66,52),point,5)
            pygame.draw.circle(screen,(255,222,128) if a.id == selected else (255,244,207),point,3)
            self.hitboxes[a.id] = pygame.Rect(point[0]-5,point[1]-5,10,10)
        return self.anchors

    def draw(self, screen, world, camera, observer, viewport, now, alpha, selected=None):
        if world.cabin and world.cabin.main(world) and world.cabin.main(world)['status']=='complete':
            from .scene_projection import CabinLens
            camera.lens=CabinLens(world.cabin.main(world))
        else:camera.lens=None
        oldclip = screen.get_clip()
        screen.set_clip(viewport)
        if camera.overview:
            result = self.draw_overview(screen,world,camera,observer,viewport,alpha,selected)
            screen.set_clip(oldclip)
            return result
        screen.fill((130,162,98),viewport)
        x0,y0,x1,y1 = camera.bounds()
        z = camera.zoom
        phase = int(now*3)%3
        if camera.lens:
            colors=dict(grass=(142,172,109),forest=(141,171,108),rock=(143,171,110),water=(103,158,173))
            for y in range(y0,y1):
                for x in range(x0,x1):
                    points=[camera.project(p) for p in ((x,y),(x+1,y),(x+1,y+1),(x,y+1))]
                    polygon=[(round(px)+viewport.x,round(py)+viewport.y) for px,py in points]
                    terrain=world.tiles[y][x]
                    snow=world.cabin.snow_at((x,y))
                    color=(221,232,225) if snow and terrain!='water' else colors[terrain]
                    pygame.draw.polygon(screen,color,polygon)
        else:
            for cy in range(y0//8,(y1+7)//8):
                for cx in range(x0//8,(x1+7)//8):
                    px,py = camera.project((cx*8,cy*8))
                    screen.blit(self.ground_chunk(world,cx,cy,z),(round(px)+viewport.x,round(py)+viewport.y))
        things = []
        people = []
        self.building_boxes.clear()
        if world.village:
            for p in world.village.projects.values():
                x,y = p['origin']
                w,h = BLUEPRINTS[p['kind']]['size']
                if x+w < x0 or x > x1 or y+h < y0 or y > y1:
                    continue
                px,py = camera.project((x,y))
                if camera.lens:
                    corners=[camera.project(point) for point in ((x,y),(x+w,y),(x,y+h),(x+w,y+h))]
                    self.building_boxes[p['id']]=pygame.Rect(round(min(v[0] for v in corners))+viewport.x,round(min(v[1] for v in corners))+viewport.y,
                        max(1,round(max(v[0] for v in corners)-min(v[0] for v in corners))),max(1,round(max(v[1] for v in corners)-min(v[1] for v in corners))))
                else:self.building_boxes[p['id']] = pygame.Rect(round(px)+viewport.x,round(py)+viewport.y,w*z,h*z)
                item = ('building',p)
                if BLUEPRINTS[p['kind']]['solid']:
                    things.append((y+h,0,item))
                else:
                    self.draw_building(screen,p,camera,viewport)
        self.anchors.clear()
        self.hitboxes.clear()
        for a in world.agents:
            if world.hearth and world.hearth.inside(a):
                continue
            pos = observer.position(a,alpha)
            x,y = camera.project(pos)
            foot = (round(x)+viewport.x,round(y)+viewport.y)
            if world.cabin and camera.lens:
                r=world.hearth.record(a);elapsed=world.tick-(r['cooldown']-240)+alpha
                if r['cooldown'] and 0<=elapsed<3:
                    ix,iy=camera.project_display(camera.lens.indoor(r['pos']));t=elapsed/3
                    foot=(round((ix+viewport.x)*(1-t)+foot[0]*t),round((iy+viewport.y)*(1-t)+foot[1]*t))
            box = pygame.Rect(foot[0]-z//2, foot[1]-round(48*z/32),z,round(48*z/32))
            if not box.inflate(60,100).colliderect(viewport):
                continue
            active = observer.visible_activity(a,alpha)
            direction = observer.directions.get(a.id,'down')
            if active == 'explore':
                direction = ('down','left','down','right')[int(now*2)%4]
            people.append((a,pos,foot,box,active,direction))
            things.append((pos[1],1,('person',a,foot,box,active,direction)))
        self.visible_tiles = 0
        for y in range(y0,y1):
            for x in range(x0,x1):
                h = visual_hash(x,y,world.seed)
                variant = terrain_variant(x,y,world.seed)
                terrain = world.tiles[y][x]
                if terrain == 'water' and not camera.lens:
                    tile = self.art.ground('water',variant,self.shore.get((x,y),0),phase,z)
                    px,py = camera.project((x,y))
                    screen.blit(tile,(round(px)+viewport.x,round(py)+viewport.y))
                self.visible_tiles += 1
                if world.village and (x,y) in world.village.reserved:
                    continue
                resource = world.resources.get(f'{x},{y}')
                amount = resource['amount'] if resource else 0
                kind = resource['kind'] if resource else None
                object_kind = None
                harvestable = False
                if terrain == 'forest' and (h%5 == 0 or kind == 'wood'):
                    object_kind = 'stump' if kind == 'wood' and not amount else 'tree'
                    harvestable = kind == 'wood' and amount > 0
                elif amount and kind in ('food','stone'):
                    object_kind = kind
                if object_kind:
                    anchor = (x+.68,y+.83)
                    things.append((anchor[1],0,('object',object_kind,anchor,h%3,harvestable)))
        # Sort by feet, not sprite tops, to preserve depth.
        for _,_,item in sorted(things,key=lambda t:(t[0],t[1],t[2][0]=='person' and t[2][1].id==selected)):
            if item[0] == 'building':
                self.draw_building(screen,item[1],camera,viewport)
            elif item[0] == 'object':
                _,kind,anchor,variant,harvestable = item
                px,py = camera.project(anchor)
                faded = kind == 'tree' and any(abs(pos[0]-anchor[0]) < .75 and anchor[1]-1.5 < pos[1] < anchor[1]+.2 for _,pos,*_ in people)
                sprite = self.art.object(kind,variant,harvestable,faded,z)
                screen.blit(sprite,(round(px)+viewport.x-sprite.get_width()//2,round(py)+viewport.y-sprite.get_height()+round(z*.1)))
            else:
                _,a,foot,box,active,direction = item
                if selected == a.id:
                    pygame.draw.ellipse(screen,(254,223,135),(foot[0]-z//2-3,foot[1]-z//7,z+6,z//3),2)
                if active == 'idle':
                    frame = 3 if int(now*10)%49 == 48 else (1 if int(now*2)%4 in (1,2) else 0)
                else:
                    frame = int(now*(2 if active == 'rest' else 7))%4
                sprite = self.art.resident(a.id,active,direction,frame,expression(a,active),z)
                screen.blit(sprite,box.topleft)
                self.anchors[a.id] = (foot[0],box.top,active)
                self.hitboxes[a.id] = box
        screen.set_clip(oldclip)
        return self.anchors

    def draw_building(self, screen, project, camera, viewport):
        stage = stage_for(project)
        source = structure(project['kind'],stage,project['owner']%10)
        if camera.lens:
            box=self.building_boxes.get(project['id'])
            if box:
                w,h=BLUEPRINTS[project['kind']]['size']
                source=source.subsurface((6,28,w*32,h*32))
                key=('cutaway',project['kind'],stage,project['owner']%10,box.width,box.height)
                if key not in self.art.textures:
                    if len(self.art.textures)>512:self.art.textures.clear()
                    self.art.textures[key]=pygame.transform.scale(source,box.size)
                screen.blit(self.art.textures[key],box)
                if project['status']!='complete':
                    pygame.draw.rect(screen,(228,182,87),(box.x,box.y,round(box.width*project['progress']/project['total']),4))
            return
        sprite = self.art.scale(('building',project['kind'],stage,project['owner']%10),source,camera.zoom)
        px,py = camera.project(project['origin'])
        left = round(px)+viewport.x-round(6*camera.zoom/32)
        top = round(py)+viewport.y-round(28*camera.zoom/32)
        screen.blit(sprite,(left,top))
        if project['status'] != 'complete':
            width = BLUEPRINTS[project['kind']]['size'][0]*camera.zoom-10
            bar = pygame.Rect(round(px)+viewport.x+5,round(py)+viewport.y-11,width,8)
            pygame.draw.rect(screen,(100,78,51),bar)
            pygame.draw.rect(screen,(235,185,81),(bar.x+1,bar.y+1,round((bar.width-2)*project['progress']/project['total']),6))

    def pick_building(self, point):
        return next((i for i,box in reversed(list(self.building_boxes.items())) if box.collidepoint(point)),None)

    def pick(self, point):
        candidates = [(rect.bottom,i) for i,rect in self.hitboxes.items() if rect.collidepoint(point)]
        return max(candidates,default=(0,None))[1]
