"""Warm pixel-art observer. Display state never enters simulation saves."""
import json
import time
from collections import OrderedDict
from pathlib import Path
import pygame
from .simulation import Simulation, DT
from .persistence import save, load
from .presentation import (LABEL, name, activity, expression, explain, decision_for,
                           selected_candidate, format_event, filtered_events)
from .viewstate import (Camera, Observer, load_settings, save_settings, place_bubble,
                        load_framing, resident_focus, close_zoom, scene_focus)
from .world_renderer import WorldRenderer
from .pixelart import person
from .construction import BUILDING_SPECS as BLUEPRINTS, STATUS, enable_building
from .hearth import enable_hearth
from .hearth_view import HearthRenderer
from .cabin import enable_cabin

CREAM = (248,238,210)
PAPER = (255,247,224)
WOOD = (115,83,55)
INK = (78,66,51)
MUTED = (137,121,93)
GREEN = (99,132,87)
GOLD = (220,178,100)


class ObserverApp:
    def __init__(self, world, savefile='world-save.json', settings_path='display-settings.json', size=(1360,900)):
        pygame.init()
        self.screen = pygame.display.set_mode(size,pygame.RESIZABLE)
        pygame.display.set_caption('Autonomous World — 小さな山小屋 / 常時透過の暮らし')
        self.fonts = {n:pygame.font.SysFont('meiryo,yugothic,msgothic,noto sans cjk jp',n) for n in (13,15,17,21,26)}
        self.text_cache = OrderedDict()
        self.wrap_cache = OrderedDict()
        self.settings_path = settings_path
        self.settings = load_settings(settings_path)
        self.savefile = savefile
        self.world = world
        self.sim = Simulation(world)
        self.observer = Observer(world)
        self.renderer = WorldRenderer(world)
        self.audio=None
        self.audio_panel=False
        if world.cabin:
            from .audio import AudioDirector
            self.audio=AudioDirector(Path(settings_path).with_name('audio-settings.json'),settings_path)
        self.hearth_renderer = HearthRenderer()
        self.room_view = False
        self.auto_room_shown = False
        self.viewport = pygame.Rect(0,86,size[0]-400,size[1]-118)
        self.settings['zoom'] = load_framing(settings_path,self.viewport.width)
        if not 20 <= self.viewport.width/self.settings['zoom'] <= 25:
            self.settings['zoom'] = close_zoom(self.viewport.width)
        self.camera = Camera(world.size,self.viewport.width,self.viewport.height,self.settings['zoom'])
        self.camera.x,self.camera.y = scene_focus(world)
        self.camera.clamp()
        if world.cabin and world.cabin.main(world):
            from .scene_projection import CabinLens
            lens=CabinLens(world.cabin.main(world))
            self.camera.x,self.camera.y=lens.cx,lens.cy
        self.detail_view = (self.camera.x,self.camera.y,self.camera.zoom)
        self.selected = world.agents[0].id if world.agents else None
        if world.village and world.agents:
            self.selected = min(world.agents,key=lambda a:(a.pos[0]+.5-self.camera.x)**2+(a.pos[1]+.5-self.camera.y)**2).id
        self.paused, self.speed, self.accumulator = False,1,0.
        self.alpha = 1.
        self.animation_time = self.real_time = 0.
        self.tab = 'status'
        self.log_scope = 'resident'
        self.log_kind = 'all'
        self.selected_project = None
        self.build_view = 'list'
        self.scroll = 0
        self.dragging = False
        self.drag_button = None
        self.running = True
        self.controls = {}
        self.notice = 'ようこそ。住民をクリックして、暮らしをのぞいてみましょう。'
        self.fps = self.draw_ms = 0.
        self.last_bubbles = []
        self.last_icons = {}
        self.last_names = {}

    def agent(self):
        return next((a for a in self.world.agents if a.id == self.selected),None)

    def text(self, value, x, y, size=15, color=INK):
        key = (str(value),size,color)
        if key not in self.text_cache:
            self.text_cache[key] = self.fonts[size].render(str(value),False,color)
            if len(self.text_cache) > 1800:
                self.text_cache.popitem(last=False)
        self.screen.blit(self.text_cache[key],(round(x),round(y)))
        return self.text_cache[key].get_rect(topleft=(round(x),round(y)))

    def wrap(self, value, x, y, width, size=15, color=INK, max_lines=20):
        key = (str(value),width,size,max_lines)
        if key not in self.wrap_cache:
            line, lines = '', []
            for char in str(value):
                if char == '\n' or self.fonts[size].size(line+char)[0] > width:
                    lines.append(line)
                    line = '' if char == '\n' else char
                else:
                    line += char
            if line:
                lines.append(line)
            if len(lines) > max_lines:
                lines = lines[:max_lines]
                lines[-1] = lines[-1][:-1]+'…'
            self.wrap_cache[key] = lines
            if len(self.wrap_cache) > 512:
                self.wrap_cache.popitem(last=False)
        lines = self.wrap_cache[key]
        for i,line in enumerate(lines):
            self.text(line,x,y+i*(size+7),size,color)
        return y+len(lines)*(size+7)

    def panel(self, rect, fill=PAPER, border=GOLD):
        pygame.draw.rect(self.screen,border,rect)
        pygame.draw.rect(self.screen,fill,rect.inflate(-4,-4))

    def button(self, key, label, rect, active=False, size=15):
        rect = pygame.Rect(rect)
        self.controls[key] = rect
        pygame.draw.rect(self.screen,WOOD,rect.move(0,2))
        pygame.draw.rect(self.screen,GREEN if active else (230,210,167),rect)
        pygame.draw.rect(self.screen,(167,144,103),rect,1)
        pygame.draw.line(self.screen,(210,224,173) if active else (255,244,206),(rect.x+2,rect.y+1),(rect.right-3,rect.y+1))
        width,height = self.fonts[size].size(label)
        self.text(label,rect.centerx-width//2,rect.centery-height//2,size,PAPER if active else INK)

    def select(self, agent_id, center=False):
        self.selected = agent_id
        self.scroll = 0
        if self.world.hearth:
            self.room_view = self.world.hearth.inside(self.agent()) and not self.world.cabin
        if center:
            self.leave_overview()
            a = self.agent()
            if a:
                self.camera.x,self.camera.y = a.pos[0]+.5,a.pos[1]+.5
                self.camera.clamp()

    def leave_overview(self):
        if self.camera.overview:
            self.camera.x,self.camera.y,self.camera.zoom = self.detail_view
            self.camera.overview = False
            self.camera.clamp()

    def toggle_overview(self):
        if self.camera.overview:
            self.leave_overview()
        else:
            self.detail_view = (self.camera.x,self.camera.y,self.camera.zoom)
            self.settings['follow'] = False
            self.camera.fit_world()

    def focus_residents(self):
        self.room_view = False
        self.leave_overview()
        self.settings['follow'] = False
        self.camera.x,self.camera.y = scene_focus(self.world)
        self.camera.clamp()

    def cycle_resident(self, offset):
        ids = [a.id for a in self.world.agents]
        if ids:
            idx = ids.index(self.selected) if self.selected in ids else 0
            self.select(ids[(idx+offset)%len(ids)],True)

    def file_action(self, kind):
        try:
            if kind == 'save':
                save(self.world,self.savefile)
                self.notice = '世界を保存しました。'
            else:
                world = load(self.savefile)
                if self.world.village is not None:
                    enable_building(world)
                if self.world.hearth is not None:
                    enable_hearth(world)
                if self.world.cabin is not None:enable_cabin(world)
                self.room_view = False
                self.auto_room_shown = False
                self.world,self.sim = world,Simulation(world)
                self.observer,self.renderer = Observer(world),WorldRenderer(world)
                self.camera.size = world.size
                if self.camera.overview:
                    self.camera.fit_world()
                elif world.village is not None:
                    self.camera.zoom = close_zoom(self.viewport.width)
                    self.camera.x,self.camera.y = scene_focus(world)
                    self.camera.clamp()
                elif world.agents and not self.settings['follow']:
                    # Loading is a scene change: keep dispersed saved residents
                    # discoverable instead of silently placing some off screen.
                    xs = [a.pos[0]+.5 for a in world.agents]
                    ys = [a.pos[1]+.5 for a in world.agents]
                    fit = min(self.viewport.width/(max(xs)-min(xs)+5),self.viewport.height/(max(ys)-min(ys)+6))
                    self.camera.zoom = max(16,min(self.camera.zoom,int(fit//4)*4))
                    self.camera.x,self.camera.y = (min(xs)+max(xs))/2,(min(ys)+max(ys))/2
                    self.camera.clamp()
                else:
                    self.camera.x,self.camera.y = scene_focus(world)
                    self.camera.clamp()
                self.accumulator,self.alpha = 0.,1.
                if not self.agent():
                    self.selected = world.agents[0].id if world.agents else None
                self.notice = '世界を読み込みました。表示設定はそのままです。'
        except (OSError,ValueError,KeyError,TypeError) as exc:
            self.notice = f'保存・読込エラー: {exc}'

    def command(self, key):
        if key=='audio':
            self.audio_panel=not self.audio_panel
        elif key.startswith('sound:') and self.audio:
            _,group,operation=key.split(':');self.audio.adjust(group,operation)
        elif key == 'hearth':
            if self.world.cabin:
                self.room_view=False;self.leave_overview();self.focus_residents()
                main=self.world.cabin.main(self.world)
                if main:
                    from .scene_projection import CabinLens
                    lens=CabinLens(main);self.camera.x,self.camera.y=lens.cx,lens.cy
                return
            if self.world.hearth and self.world.hearth.house is not None:
                self.room_view = not self.room_view
                self.auto_room_shown = True
                self.settings['follow'] = False
            else:
                self.notice = '最初の家が完成すると、暖炉のある共有ラウンジを観察できます。'
        elif key == 'pause':
            self.paused = not self.paused
        elif key.startswith('speed:'):
            self.speed,self.paused = int(key.split(':')[1]),False
        elif key in ('save','load'):
            self.file_action(key)
        elif key.startswith('toggle:'):
            option = key.split(':')[1]
            if option == 'follow':
                self.leave_overview()
            self.settings[option] = not self.settings[option]
        elif key == 'reset':
            self.room_view = False
            self.settings['follow'] = False
            self.leave_overview()
            self.camera.reset()
        elif key == 'focus':
            self.focus_residents()
        elif key == 'overview':
            self.room_view = False
            self.toggle_overview()
        elif key == 'prev':
            self.cycle_resident(-1)
        elif key == 'next':
            self.cycle_resident(1)
        elif key.startswith('tab:'):
            self.tab,self.scroll = key.split(':')[1],0
        elif key.startswith('project:'):
            project = self.world.village.projects.get(key.split(':')[1]) if self.world.village else None
            if project:
                self.room_view = False
                self.selected_project = project['id']
                self.selected = project['owner']
                self.tab = 'buildings'
                self.leave_overview()
                w,h = BLUEPRINTS[project['kind']]['size']
                self.camera.x,self.camera.y = project['origin'][0]+w/2,project['origin'][1]+h/2
                self.settings['follow'] = False
                self.camera.clamp()
                if self.world.hearth and not self.world.cabin and str(project['id'])==self.world.hearth.house:
                    self.room_view = True
        elif key == 'build_view':
            self.build_view = 'journal' if self.build_view=='list' else 'list'
            self.scroll = 0
        elif key.startswith('resident:'):
            self.select(int(key.split(':')[1]),True)
        elif key == 'scope':
            self.log_scope = 'all' if self.log_scope == 'resident' else 'resident'
            self.scroll = 0
        elif key == 'kind':
            kinds = ['all','gather','eat','rest','explore','greet','failure']
            if self.world.village:
                kinds += ['plan_build','build']
            if self.world.hearth:
                kinds += ['go_hearth','snug']
            self.log_kind = kinds[(kinds.index(self.log_kind)+1)%len(kinds)]
            self.scroll = 0

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            width,height = max(1100,event.w),max(760,event.h)
            self.screen = pygame.display.set_mode((width,height),pygame.RESIZABLE)
            self.viewport.size = (width-400,height-118)
            self.camera.width,self.camera.height = self.viewport.size
            if self.camera.overview:
                self.camera.fit_world()
            else:
                self.camera.clamp()
        elif event.type == pygame.KEYDOWN:
            commands = {pygame.K_SPACE:'pause',pygame.K_1:'speed:1',pygame.K_2:'speed:5',pygame.K_3:'speed:20',
                        pygame.K_F5:'save',pygame.K_F9:'load',pygame.K_f:'toggle:follow',pygame.K_HOME:'reset',
                        pygame.K_i:'toggle:icons',pygame.K_b:'toggle:bubbles',pygame.K_n:'toggle:names',
                        pygame.K_p:'toggle:fps',pygame.K_l:'toggle:logs',pygame.K_LEFTBRACKET:'prev',pygame.K_RIGHTBRACKET:'next',
                        pygame.K_m:'overview',pygame.K_c:'focus',pygame.K_h:'hearth',pygame.K_a:'audio'}
            if event.key in commands:
                self.command(commands[event.key])
            elif event.key == pygame.K_F12:
                Path('screenshots').mkdir(exist_ok=True)
                path = f'screenshots/world-{self.world.tick}.png'
                pygame.image.save(self.screen,path)
                self.notice = f'撮影しました: {path}'
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                clicked = next((key for key,r in self.controls.items() if r.collidepoint(event.pos)),None)
                if clicked:
                    self.command(clicked)
                    return
            if self.viewport.collidepoint(event.pos) and event.button in (1,2,3):
                resident = self.renderer.pick(event.pos) if event.button == 1 else None
                if resident is not None:
                    self.select(resident)
                elif self.renderer.pick_building(event.pos) is not None:
                    self.command('project:'+str(self.renderer.pick_building(event.pos)))
                elif self.camera.overview and event.button == 1:
                    target = self.camera.unproject((event.pos[0]-self.viewport.x,event.pos[1]-self.viewport.y))
                    self.leave_overview()
                    self.camera.x,self.camera.y = target
                    self.camera.clamp()
                elif not self.room_view:
                    self.dragging,self.drag_button = True,event.button
        elif event.type == pygame.MOUSEBUTTONUP and event.button == self.drag_button:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.settings['follow'] = False
            self.camera.pan(*event.rel)
        elif event.type == pygame.MOUSEWHEEL:
            mouse = getattr(event,'pos',pygame.mouse.get_pos())
            if self.viewport.collidepoint(mouse):
                if self.room_view:
                    return
                zoom = self.detail_view[2] if self.camera.overview else self.camera.zoom
                self.camera.set_zoom(zoom+event.y*4,(mouse[0]-self.viewport.x,mouse[1]-self.viewport.y))
                self.settings['zoom'] = self.camera.zoom
            else:
                self.scroll = max(0,self.scroll-event.y*2)

    def update(self, elapsed, keys=None, time_budget=None):
        elapsed = max(0.,elapsed)
        self.real_time += elapsed
        if not self.paused:
            self.animation_time += elapsed
            self.accumulator += elapsed*self.speed
            steps = min(100,int((self.accumulator+1e-9)/DT))
            processed = 0
            started = time.perf_counter()
            for _ in range(steps):
                self.observer.before_step(self.world)
                self.sim.step()
                self.observer.after_step(self.world)
                processed += 1
                if time_budget is not None and time.perf_counter()-started >= time_budget:
                    break
            self.accumulator -= processed*DT
            if self.world.tick:
                self.alpha = min(1.,self.accumulator/DT)
        if keys:
            dx = int(bool(keys[pygame.K_RIGHT]))-int(bool(keys[pygame.K_LEFT]))
            dy = int(bool(keys[pygame.K_DOWN]))-int(bool(keys[pygame.K_UP]))
            if dx or dy:
                self.settings['follow'] = False
                self.camera.pan(-dx*elapsed*330,-dy*elapsed*330)
        a = self.agent()
        if self.world.hearth:
            inside = [b for b in self.world.agents if self.world.hearth.inside(b)]
            if not self.world.cabin and not self.auto_room_shown and len(inside)>=3:
                self.room_view = True
                self.auto_room_shown = True
                if a not in inside:
                    self.selected = inside[0].id
            if self.settings['follow'] and a and not self.world.cabin:
                self.room_view = self.world.hearth.inside(a)
        if self.settings['follow'] and a and not self.camera.overview:
            self.camera.follow(self.observer.position(a,self.alpha),elapsed)
        self.observer.update_bubbles(self.world,self.real_time,self.alpha)
        if self.audio:self.audio.update(self,elapsed)

    def draw_overlays(self):
        self.last_bubbles,self.last_icons,self.last_names = [],{},{}
        self.last_icon_boxes = {}
        self.overlay_groups = {}
        if self.world.cabin:
            return self.draw_cabin_overlays()
        if self.camera.overview and not self.room_view:
            return
        oldclip = self.screen.get_clip()
        self.screen.set_clip(self.viewport)
        icon_rects,name_rects = [],[]
        visible = {i:v for i,v in self.renderer.anchors.items() if self.viewport.collidepoint((v[0],v[1]+20))}
        groups = {}
        for i,(x,y,_) in visible.items():
            groups.setdefault((x,y),[]).append(i)
        self.overlay_groups = {}
        for ids in groups.values():
            representative = self.selected if self.selected in ids else max(ids)
            self.overlay_groups[representative] = tuple(ids)
        visible = {i:visible[i] for i in self.overlay_groups}
        for i,(x,y,active) in visible.items():
            name_h = 19 if self.settings['names'] else 0
            if self.settings['names']:
                count = len(self.overlay_groups[i])
                label = name(i)+(f' +{count-1}' if count > 1 else '')
                w,h = self.fonts[13].size(label)
                box = pygame.Rect(round(x-w/2)-4,y-21,w+8,19)
                pygame.draw.rect(self.screen,(247,234,192),box)
                self.text(label,box.x+4,box.y+1,13,GREEN if i == self.selected else INK)
                self.last_names[i] = box
                name_rects.append(box)
        if self.settings['icons']:
            ordered = sorted(visible.items(),key=lambda item:item[0] != self.selected)
            for i,(x,y,active) in ordered:
                if active == 'idle':
                    continue
                name_h = 19 if self.settings['names'] else 0
                pic = self.renderer.art.action_icon(active,self.camera.zoom)
                box = None
                # Reserve all labels before icons; dense neighbours must not
                # paint a tool over somebody else's name.
                for lift in range(0,55,18):
                    trial = pic.get_rect(midbottom=(x,y-name_h-7-lift))
                    if self.viewport.contains(trial) and not any(trial.colliderect(r) for r in name_rects+icon_rects):
                        box = trial
                        break
                if box is not None:
                    self.screen.blit(pic,box)
                    self.last_icons[i] = active
                    self.last_icon_boxes[i] = box
                    icon_rects.append(box)
        occupied = name_rects+icon_rects
        if self.settings['bubbles']:
            for i,bubble in self.observer.bubbles.items():
                if i not in visible:
                    continue
                x,y,_ = visible[i]
                w,h = self.fonts[15].size(bubble['text'])
                anchor = (x,y-(60 if self.settings['icons'] else 31))
                box = place_bubble(anchor,(w+22,h+14),self.viewport,occupied)
                if box:
                    self.panel(box,PAPER,WOOD)
                    self.text(bubble['text'],box.x+11,box.y+5,15)
                    self.last_bubbles.append((i,box,bubble['text']))
        self.screen.set_clip(oldclip)

    def draw_cabin_overlays(self):
        """One selected label and at most one bubble, never over a resident."""
        visible=self.renderer.anchors
        occupied=list(self.renderer.hitboxes.values())
        clip=self.screen.get_clip();self.screen.set_clip(self.viewport)
        if self.selected in visible:
            x,y,active=visible[self.selected]
            if self.settings['names']:
                w,h=self.fonts[13].size(name(self.selected))
                box=place_bubble((x,y-4),(w+10,h+5),self.viewport,occupied)
                if box:
                    self.panel(box,PAPER,WOOD);self.text(name(self.selected),box.x+5,box.y+1,13,GREEN)
                    self.last_names[self.selected]=box
            if self.settings['icons']:
                pic=self.renderer.art.action_icon(active,self.camera.zoom)
                box=place_bubble((x,y-30),pic.get_size(),self.viewport,occupied)
                if box:
                    self.screen.blit(pic,box);self.last_icons[self.selected]=active;self.last_icon_boxes[self.selected]=box
        if self.settings['bubbles']:
            bubbles=sorted(self.observer.bubbles.items(),key=lambda item:item[0]!=self.selected)
            for i,b in bubbles:
                if i not in visible:continue
                x,y,_=visible[i];w,h=self.fonts[15].size(b['text'])
                box=place_bubble((x,y-45),(w+20,h+12),self.viewport,occupied)
                if box:
                    self.panel(box,PAPER,WOOD);self.text(b['text'],box.x+10,box.y+4,15)
                    self.last_bubbles.append((i,box,b['text']));break
        self.screen.set_clip(clip)

    def draw_toolbar(self):
        w,h = self.screen.get_size()
        self.panel(pygame.Rect(0,0,w,85),CREAM,WOOD)
        self.button('pause','再開' if self.paused else '一時停止',(12,9,88,29),self.paused)
        for x,speed in ((110,1),(168,5),(226,20)):
            self.button(f'speed:{speed}',f'{speed}倍',(x,9,50,29),self.speed==speed and not self.paused)
        self.button('save','保存 F5',(290,9,83,29))
        self.button('load','読込 F9',(383,9,83,29))
        seconds = int(self.world.tick*DT)
        if self.world.hearth:
            minutes = int(self.world.hearth.hour(self.world)*60)
            from .game_clock import label
            self.text(f'Day {1+(1600+self.world.tick)//2400}  {minutes//60:02d}:{minutes%60:02d} {label(self.world)} | {len(self.world.agents)}人',490,13,17)
        else:
            self.text(f'{seconds//3600:02d}:{seconds//60%60:02d}:{seconds%60:02d}  |  seed {self.world.seed}  |  {len(self.world.agents)}人',490,13,17)
        if self.settings['fps']:
            self.text(f'{self.fps:4.1f} FPS',w-143,13,17,GREEN)
        if self.audio:self.button('audio','音 A',(w-226,10,68,27),self.audio_panel,13)
        if self.accumulator >= DT:
            self.text('進行を処理中',w-250,53,13,MUTED)
        for x,key,label,width in ((12,'icons','行動アイコン',113),(133,'bubbles','吹き出し',90),(231,'names','住民名',78),(317,'fps','FPS',64),(389,'logs','ログ',65)):
            self.button('toggle:'+key,label,(x,47,width,26),self.settings[key],13)
        self.button('reset','世界中央 Home',(465,47,134,26),False,13)
        self.button('focus','住民へ C',(609,47,88,26),False,13)
        self.button('overview','拡大へ M' if self.camera.overview else '全体図 M',(707,47,100,26),self.camera.overview,13)
        if self.world.hearth:
            self.button('hearth','山小屋へ H' if self.world.cabin else '屋外へ H' if self.room_view else '暖かい部屋 H',(817,47,126,26),self.room_view,13)
        elif w >= 1280 and self.accumulator < DT:
            self.text('土地をクリックして拡大' if self.camera.overview else 'ドラッグ移動 / ホイール拡縮',822,51,13,MUTED)

    def draw_header(self,a):
        x = self.viewport.right
        self.panel(pygame.Rect(x,86,400,self.screen.get_height()-118),CREAM,WOOD)
        face = self.renderer.art.scale(('face',a.id%10,expression(a)),person(a.id,'idle','down',0,expression(a)).subsurface((4,0,25,26)),80)
        self.panel(pygame.Rect(x+16,104,76,76),PAPER,GOLD)
        self.screen.blit(face,(x+22,109))
        self.text(name(a.id),x+108,103,26)
        location = ('山小屋の中 ' if self.world.cabin else '共有ラウンジ ')+str(tuple(self.world.hearth.record(a)['pos'])) if self.world.hearth and self.world.hearth.inside(a) else f'屋外 ({a.pos[0]}, {a.pos[1]})'
        self.text(f'ID {a.id}  /  {location}',x+108,139,13,MUTED)
        active = self.observer.visible_activity(a,self.alpha)
        status = LABEL[active]
        if active == 'move' and a.action:
            status += ' → '+LABEL[a.action['kind']]
        self.text(status,x+108,161,15,GREEN)
        self.button('prev','＜',(x+16,191,35,27))
        self.button('next','＞',(x+59,191,35,27))
        self.button('toggle:follow','追従中 F' if self.settings['follow'] else 'カメラ追従 F',(x+108,191,165,27),self.settings['follow'])
        self.text('共有ラウンジ' if self.room_view else '全体マップ' if self.camera.overview else f'{self.camera.zoom}px / タイル',x+280,197,13,MUTED)
        tabs = [('status','暮らし'),('history','履歴'),('utility','AI詳細'),('residents','住民一覧')]
        if self.world.village:
            tabs.append(('buildings','建築'))
        step = 76 if self.world.village else 94
        for i,(key,title) in enumerate(tabs):
            self.button('tab:'+key,title,(x+14+i*step,232,step-6,29),self.tab==key)

    def draw_status(self,a):
        x = self.viewport.right+17
        self.scroll = min(self.scroll,max(0,(890-self.screen.get_height()+23)//24))
        y = 279-self.scroll*24
        title = 'いまの行動を選んだ理由' if a.action else '直近の判断理由（行動終了）' if decision_for(a) else 'これからの行動'
        self.text(title,x,y,15,GREEN)
        self.panel(pygame.Rect(x,y+26,366,90),PAPER,GOLD)
        snapshot = self.observer.snapshots.get(a.id)
        candidate = a.action or (snapshot.get('candidate') if snapshot else None)
        self.wrap(explain(a,candidate=candidate,snapshot=snapshot),x+12,y+37,340,15,max_lines=3)
        y += 130
        if self.world.hearth and self.world.hearth.inside(a):
            r=self.world.hearth.record(a)
            self.text(f'体の冷え {r["cold"]:.0f} / 最短の滞在 あと{max(0,r["until"]-self.world.tick)*DT:.0f}秒',x,y-4,13,GREEN)
            y+=23
        project = self.world.village.active(a.id) if self.world.village else None
        goal = BLUEPRINTS[project['kind']]['name']+'を建てる' if project else LABEL[a.goal]
        self.text('長期目標  '+goal,x,y,17)
        y += 38
        if self.world.village:
            home = self.world.village.projects.get(str(self.world.village.homes.get(str(a.id))))
            if self.world.cabin:
                main=self.world.cabin.main(self.world)
                text='みんなの山小屋 #'+str(main['id']) if main else 'みんなの山小屋を計画中'
            else:text='自宅: '+(BLUEPRINTS[home['kind']]['name']+f' #{home["id"]}' if home else 'まだありません')
            self.text(text,x,y-9,13,MUTED)
            y += 23
        colors = {'hunger':(199,134,86),'fatigue':(150,144,180),'health':(110,156,103),'comfort':(192,160,100),'social':(180,130,148),'exploration':(111,155,167)}
        for key,value in a.needs.items():
            self.text(LABEL[key],x,y,13)
            bar = pygame.Rect(x+91,y+3,215,12)
            pygame.draw.rect(self.screen,(218,205,172),bar)
            pygame.draw.rect(self.screen,colors[key],(bar.x,bar.y,round(bar.width*value/100),bar.height))
            self.text(f'{value:3.0f}',x+320,y-1,13)
            y += 27
        self.text('性格',x,y+8,15,GREEN)
        y += 36
        for j,key in enumerate(a.personality):
            self.text(f'{LABEL[key]}  {a.personality[key]:.2f}',x+(j%2)*185,y+(j//2)*25,13)
        y += 85
        self.text('所持品',x,y,15,GREEN)
        y += 27
        self.text('  /  '.join(f'{LABEL[k]} {v}' for k,v in a.inventory.items()),x,y,15)
        y += 36
        if self.settings['logs'] and y+30 < self.screen.get_height()-35:
            self.text('最近の出来事  ·  詳細は「履歴」へ',x,y,13,MUTED)
            for e in filtered_events(self.world,a.id)[:2]:
                y += 22
                if y < self.screen.get_height()-45:
                    self.wrap(format_event(e),x,y,365,13,max_lines=1)

    def draw_history(self,a):
        x = self.viewport.right+16
        if not self.settings['logs']:
            self.wrap('ログ表示はOFFです。上部の「ログ」で再表示できます。元のログは引き続き記録されています。',x,295,365,17)
            return
        self.button('scope','この住民' if self.log_scope == 'resident' else '全住民',(x,279,102,27),self.log_scope=='resident')
        title = 'すべて' if self.log_kind == 'all' else '再計画' if self.log_kind == 'failure' else LABEL[self.log_kind]
        self.button('kind','種類: '+title,(x+113,279,147,27))
        self.text('クリックで切替 / 新しい順',x,320,13,MUTED)
        events = filtered_events(self.world,a.id if self.log_scope == 'resident' else None,self.log_kind)
        max_rows = max(1,(self.screen.get_height()-400)//70)
        self.scroll = min(self.scroll,max(0,len(events)-max_rows))
        y = 351
        for e in events[self.scroll:self.scroll+max_rows]:
            self.panel(pygame.Rect(x,y,366,62),(241,235,201) if e['agent']==a.id else PAPER,(166,180,128) if e['agent']==a.id else GOLD)
            self.wrap(format_event(e),x+9,y+8,347,13,max_lines=2)
            y += 70
        self.text(f'{len(events)}件  /  パネル上ホイールでスクロール',x,self.screen.get_height()-57,13,MUTED)

    def draw_utility(self,a):
        x = self.viewport.right+17
        event = decision_for(a)
        self.text('実際の判断記録',x,280,17,GREEN)
        self.text('S = .35N + .25G + .20P + .20C − D',x,310,15)
        self.text('N欲求 / G目標 / P性格 / C社会価値 / D費用',x,337,13,MUTED)
        if not event:
            self.text('まだ判断記録がありません。',x,383)
            return
        chosen = selected_candidate(a,event)
        self.text(f'判断時刻 {event["tick"]*DT:.2f}秒',x,369,13,MUTED)
        self.wrap('原文: '+event['message'],x,394,365,13,max_lines=2)
        y = 454
        pool = sorted(event.get('scores',[]),key=lambda c:c['score'],reverse=True)
        max_rows = max(1,(self.screen.get_height()-550)//64)
        self.scroll = min(self.scroll,max(0,len(pool)-max_rows))
        for c in pool[self.scroll:self.scroll+max_rows]:
            selected = chosen and c['kind']==chosen['kind'] and abs(c['score']-chosen['score']) < 1e-9 and c.get('resource')==chosen.get('resource')
            self.panel(pygame.Rect(x,y,366,58),(235,238,200) if selected else PAPER,GREEN if selected else GOLD)
            title = LABEL[c['kind']]+(' · '+LABEL[c['resource']] if c.get('resource') else '')
            self.text(('選択  ' if selected else '')+title+f'   S {c["score"]:.3f}',x+8,y+5,15)
            self.text('  '.join(f'{k}={v:.2f}' for k,v in c['parts'].items()),x+8,y+31,13,MUTED)
            y += 64
        self.wrap('候補を事前検証し、進行中の行動は継続。緊急時の切替差は0.08です。',x,self.screen.get_height()-90,365,13,MUTED,max_lines=2)

    def draw_residents(self):
        x = self.viewport.right+17
        self.text('住民を選んで、その場所へ',x,280,17,GREEN)
        height = self.screen.get_height()
        max_rows = max(1,(height-365)//51)
        agents = self.world.agents
        self.scroll = min(self.scroll,max(0,len(agents)-max_rows))
        for i,a in enumerate(agents[self.scroll:self.scroll+max_rows]):
            y = 318+i*51
            self.button(f'resident:{a.id}','',(x,y,366,45),a.id==self.selected)
            sprite = self.renderer.art.resident(a.id,'idle','down',0,expression(a),24)
            self.screen.blit(sprite,(x+9,y+3))
            self.text(name(a.id),x+48,y+4,15,PAPER if a.id==self.selected else INK)
            self.text(f'{LABEL[activity(a)]}  ({a.pos[0]}, {a.pos[1]})',x+150,y+15,13,PAPER if a.id==self.selected else INK)
        self.text('[ / ] キーでも住民を切り替えられます',x,height-57,13,MUTED)

    def draw_buildings(self,a):
        x = self.viewport.right+16
        village = self.world.village
        if village is None:
            self.text('互換モードでは建築は無効です。',x,290)
            return
        self.button('build_view','建築記録へ' if self.build_view=='list' else '計画一覧へ',(x,280,130,28))
        complete = sum(p['status']=='complete' for p in village.projects.values())
        self.text(f'完成 {complete} / 計画 {len(village.projects)}',x+144,286,13,GREEN)
        if self.build_view=='journal':
            events = list(reversed(village.journal))
            count = max(1,(self.screen.get_height()-380)//64)
            self.scroll = min(self.scroll,max(0,len(events)-count))
            for i,event in enumerate(events[self.scroll:self.scroll+count]):
                yy = 324+i*64
                self.panel(pygame.Rect(x,yy,366,58))
                self.wrap(format_event(event),x+8,yy+6,348,13,max_lines=2)
            return
        p = village.projects.get(str(self.selected_project)) or village.active(a.id)
        y = 323
        if p:
            self.panel(pygame.Rect(x,y,366,128))
            spec = BLUEPRINTS[p['kind']]
            self.text(f'#{p["id"]} {spec["name"]} / {name(p["owner"])}',x+9,y+8,17)
            self.text(f'{STATUS[p["status"]]}  {p["progress"]}/{p["total"]}  ({p["progress"]/p["total"]:.0%})',x+9,y+36,15,GREEN)
            self.text('材料 '+('確定消費済み' if p['paid'] else '未消費')+' / '+' '.join(f'{LABEL[k]}{n}' for k,n in spec['cost'].items()),x+9,y+61,13)
            self.wrap('場所 '+str(tuple(p['origin']))+(' / '+p['pause_reason'] if p['pause_reason'] else ' / 作業地点 '+str(tuple(p['work_pos']))),x+9,y+86,348,13,max_lines=2)
            y += 140
        else:
            self.wrap('住民が建築計画を選ぶと、ここに場所・材料・進捗が表示されます。',x,y,366,15,max_lines=2)
            y += 65
        projects = list(reversed(village.projects.values()))
        count = max(1,(self.screen.get_height()-y-56)//76)
        self.scroll = min(self.scroll,max(0,len(projects)-count))
        for i,p in enumerate(projects[self.scroll:self.scroll+count]):
            yy = y+i*76
            self.button(f'project:{p["id"]}','',(x,yy,366,66),p['id']==self.selected_project)
            color = PAPER if p['id']==self.selected_project else INK
            self.text(f'#{p["id"]} {BLUEPRINTS[p["kind"]]["name"]} · {name(p["owner"])}',x+8,yy+5,15,color)
            self.text(f'{STATUS[p["status"]]}  {p["progress"]/p["total"]:.0%}  /  座標 {tuple(p["origin"])}',x+8,yy+30,13,color)
            pygame.draw.rect(self.screen,WOOD,(x+8,yy+54,348,5))
            pygame.draw.rect(self.screen,(153,185,107),(x+8,yy+54,round(348*p['progress']/p['total']),5))
        self.text('クリックで場所へ / ホイールで一覧を移動',x,self.screen.get_height()-56,13,MUTED)

    def render(self):
        started = time.perf_counter()
        self.controls.clear()
        if self.room_view and not self.world.cabin and self.world.hearth and self.world.hearth.house is not None:
            self.hearth_renderer.draw(self)
        else:
            self.renderer.draw(self.screen,self.world,self.camera,self.observer,self.viewport,self.animation_time,self.alpha,self.selected)
            if self.world.cabin:
                from .game_clock import darkness
                overlay=self.renderer.art.textures.get(('night',self.viewport.size))
                if overlay is None:
                    overlay=pygame.Surface(self.viewport.size);overlay.fill((32,43,65));self.renderer.art.textures['night',self.viewport.size]=overlay
                overlay.set_alpha(darkness(self.world));self.screen.blit(overlay,self.viewport)
                if not self.camera.overview:
                    from .cabin_view import draw
                    clip=self.screen.get_clip();self.screen.set_clip(self.viewport);draw(self);self.screen.set_clip(clip)
        self.draw_overlays()
        self.draw_toolbar()
        a = self.agent()
        if a and not self.audio_panel:
            self.draw_header(a)
            self.screen.set_clip(pygame.Rect(self.viewport.right+3,273,394,self.screen.get_height()-308))
            {'status':self.draw_status,'history':self.draw_history,'utility':self.draw_utility,'buildings':self.draw_buildings}.get(self.tab,lambda _:self.draw_residents())(a)
            self.screen.set_clip(None)
        elif self.audio_panel:
            self.draw_audio_settings()
        bottom = pygame.Rect(0,self.screen.get_height()-32,self.screen.get_width(),32)
        self.panel(bottom,CREAM,WOOD)
        self.text('全体マップ：土地をクリックして拡大 / Mで戻る / 金色は選択住民' if self.camera.overview else self.notice,13,bottom.y+7,13)
        self.text('小さな山小屋 / 屋根は常に薄く表示',self.screen.get_width()-287,bottom.y+7,13,MUTED)
        self.draw_ms = (time.perf_counter()-started)*1000

    def close(self):
        if self.audio:self.audio.close()
        zoom = self.detail_view[2] if self.camera.overview else self.camera.zoom
        self.settings['zoom'] = zoom
        try:
            save_settings(self.settings_path,self.settings,detail_zoom=zoom)
        except OSError:
            pass
        pygame.quit()

    def draw_audio_settings(self):
        x=self.viewport.right
        self.panel(pygame.Rect(x,86,400,self.screen.get_height()-118),CREAM,WOOD)
        self.text('静かな暮らしの音',x+20,109,26)
        self.button('audio','暮らしに戻る A',(x+20,153,150,28),False,13)
        if not self.audio:
            self.wrap('この互換モードでは音声を有効にしていません。',x+20,205,350,17);return
        self.text('BGMは世界共通。曲が終わってから次の曲へ。',x+20,204,13,MUTED)
        for i,(key,title) in enumerate((('music','BGM'),('environment','環境音'),('effects','生活の効果音'))):
            y=250+i*105
            self.text(title+f'   {self.audio.prefs[key]*100:.0f}%',x+20,y,17,GREEN)
            self.button('sound:'+key+':-', '－',(x+20,y+34,48,28))
            self.button('sound:'+key+':+', '＋',(x+78,y+34,48,28))
            self.button('sound:'+key+':mute','ミュート中' if self.audio.prefs['muted'][key] else 'ミュート',(x+143,y+34,115,28),self.audio.prefs['muted'][key],13)
        y=580
        self.wrap('実録ピアノ：Meta Piano（CC0）\n生活音：Meta / Oculus Audio Pack（CC BY 4.0）\n暖炉：PagDev、猫：Kerzoven（CC0）\n曲はこのゲーム用のオリジナルです。\n編集内容・配布元・ライセンス：AUDIO_CREDITS.md',x+20,y,350,13,max_lines=10)
        if not self.audio.enabled:self.wrap('音声デバイスを開けないため、無音で続けています。',x+20,790,350,13,max_lines=2)
        elif self.audio.failed:self.wrap('読めない音源はスキップしています。',x+20,790,350,13,max_lines=2)


def run(world, savefile, smoke_frames=0, screenshot=None, benchmark=None, initial_speed=1, settings_path='display-settings.json'):
    app = ObserverApp(world,savefile,settings_path)
    app.speed = initial_speed
    clock = pygame.time.Clock()
    frames = 0
    samples,draws = [],[]
    app.render()
    while app.running:
        elapsed = clock.tick(30)/1000
        start = time.perf_counter()
        for event in pygame.event.get():
            app.handle(event)
        app.update(elapsed,pygame.key.get_pressed(),time_budget=.012)
        app.fps = clock.get_fps()
        app.render()
        pygame.display.flip()
        frames += 1
        if frames > 15:
            samples.append(time.perf_counter()-start)
            draws.append(app.draw_ms)
        if smoke_frames and frames >= smoke_frames:
            break
    if screenshot:
        Path(screenshot).parent.mkdir(parents=True,exist_ok=True)
        pygame.image.save(app.screen,screenshot)
    if benchmark:
        ordered = sorted(samples)
        report = dict(frames=frames,speed=app.speed,ticks=app.world.tick,
                      average_work_ms=round(sum(samples)/max(1,len(samples))*1000,3),
                      p95_work_ms=round(ordered[min(len(ordered)-1,int(len(ordered)*.95))]*1000,3) if ordered else 0,
                      average_draw_ms=round(sum(draws)/max(1,len(draws)),3),
                      measured_fps=round(app.fps,2),driver=pygame.display.get_driver(),
                      viewport=list(app.viewport.size),zoom=app.camera.zoom,
                      visible_tiles=app.renderer.visible_tiles,scaled_cache=len(app.renderer.art.scaled))
        Path(benchmark).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    result = app.world
    app.close()
    return result
