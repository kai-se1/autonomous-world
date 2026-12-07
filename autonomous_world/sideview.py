"""Playable side-view observer. Run with python -m autonomous_world.sideview."""
import argparse,json,math,time
from pathlib import Path
from .sideworld import SideWorld,NAMES,LABELS,DECORATIONS,MAX_ROOM_COMFORT
INK=(52,48,49)
CREAM=(248,237,205)
WOOD=(114,78,54)
from .audio import AudioDirector
from .game_clock import period,label

ACTION={'home':'帰宅','gather':'採集','build':'増築','explore':'探索','greet':'交流','rest':'休息','sleep':'睡眠','cook':'料理','eat':'食事','craft':'家具制作','exit':'外出'}

class SideAudio:
    def __init__(self,path):
        legacy=Path('audio-settings.json') if Path('audio-settings.json').exists() else Path('display-settings.json')
        self.manager=AudioDirector(path,legacy);self.previous={};self.world_id=None
        self.batch=0;self.fire_remaining=0
    def update(self,app,dt):
        a=self.manager;w=app.world;a.now+=max(0,dt)
        if not a.enabled:return
        song=a.schedule.due(a.now,period(w),a.level('music')>0)
        if song and not a.channels[0].get_busy():
            sound=a.sound('bgm-'+song)
            if sound:a.channels[0].play(sound,fade_ms=2500);a.schedule.start(a.now,song,sound.get_length())
            else:a.schedule.next_at=a.now+30
        a.channels[0].set_volume(a.level('music'))
        gain,pan=self.gain(app,w.house['x'],True)
        a.loop('fire',1,gain*.6 if w.fire['lit'] else 0,pan,dt)
        a.loop('simmer',2,gain*.35 if w.kitchen['paid'] else 0,pan,dt)
        curled=any(p['place']['zone']=='cabin' and p['kind']=='cat' and p['pose']=='curl' for p in w.pets)
        a.loop('purr',3,gain*.14 if curled else 0,pan,dt)
        a.loop('wind',4,.025 if app.scene.room else .1*min(1,app.scene.zoom/1.25),0,dt)
        water=0 if app.scene.room else self.gain(app,98)[0]*.13
        a.loop('water',5,water,0,dt)
        current={r.id:(json.dumps(r.place,sort_keys=True),(r.action or {}).get('kind'),r.place['zone']) for r in w.agents}
        new_world=self.world_id!=id(w)
        if new_world:self.world_id=id(w);self.previous=current;self.batch=w.metrics['batches'];self.fire_remaining=w.fire['remaining']
        if not app.paused and not new_world:
            for r in w.agents:
                old=self.previous.get(r.id);new=current[r.id]
                if old is None:continue
                indoor=r.place['zone']=='cabin';x=w.house['x'] if indoor else r.place['x'];g,p=self.gain(app,x,indoor)
                if old[2]!=new[2]:a.effect('door-open' if indoor else 'door-close',g*.35,p,2,'door')
                elif old[0]!=new[0]:
                    surface='wood' if indoor or 92<=x<=107 else 'grass';a.take+=1
                    a.effect('step-'+surface+'-'+str(1+a.take%2),g*.25,p,.7,'step')
                if new[1]=='eat' and old[1]!='eat':a.effect('dish',g*.3,p,2,'dish')
                if new[1]=='sleep' and old[1]!='sleep':a.effect('cloth-1',g*.2,p,4,'cloth')
                action=r.action or {}
                arrived=(tuple(r.place['cell'])==tuple(action.get('target',()))) if indoor else abs(action.get('target',x)-x)<.08
                if arrived and action.get('kind') in ('build','craft'):a.effect('wood',g*.2,p,2,'work')
            if w.kitchen['paid'] and w.kitchen['progress']<6:a.effect('chop',gain*.3,pan,2,'chop')
            if w.metrics['batches']!=self.batch:a.effect('dish',gain*.3,pan,2,'dish')
            if w.fire['remaining']>self.fire_remaining:a.effect('wood',gain*.3,pan,3,'wood')
            if a.now>=a.next_pet:
                p=next((p for p in w.pets if p['pose']=='curl'),None)
                if p:
                    g,pan=self.gain(app,w.house['x'],p['place']['zone']=='cabin');a.effect(p['kind'],g*.25,pan,38,'pet')
                a.next_pet=a.now+48
        self.previous=current;self.batch=w.metrics['batches'];self.fire_remaining=w.fire['remaining']
    def gain(self,app,x,indoor=False):
        if app.scene.room:return (1.,0.) if indoor else (.08,0.)
        px,_=app.scene.project(x,14)
        gain=max(0,1-abs(px-320)/350)*min(1,app.scene.zoom/1.25)
        return gain*(.14 if indoor else 1),max(-.7,min(.7,(px-320)/400))
    def close(self):self.manager.close()

class SideApp:
    def __init__(self,world=None,savefile='sideview-save.json',audio=True,resident_skins=None):
        global pygame,Scene,rect
        import pygame
        from .sideart import Scene,rect
        pygame.init();self.screen=pygame.display.set_mode((1280,800),pygame.RESIZABLE)
        pygame.display.set_caption('Autonomous World — こもれびの谷 / 横視点の暮らし')
        self.canvas=pygame.Surface((640,400));self.world=world or SideWorld()
        self.fonts={n:pygame.font.SysFont('meiryo,yugothic,msgothic,noto sans cjk jp',n) for n in (9,10,11,12,14,18)}
        self.scene=Scene(resident_skins);self.selected=0;self.follow=False;self.follow_question=False;self.asked=None
        self.furniture_panel=False
        self.panel=False;self.history_panel=False;self.sound_panel=False;self.paused=False;self.speed=1;self.running=True
        self.previous_places={};self.controls={};self.mouse=(0,0);self.drag=None;self.anim=0.;self.accumulator=0.;self.fps=0
        self.savefile=Path(savefile);self.notice='家をクリックすると、室内を観察できます。'
        self.audio=SideAudio('sideview-settings/audio-settings.json') if audio else None
        self.factor=2;self.offset=(0,0)
        self.text_cache={}
        self.scaled_canvas=None
    def text(self,value,x,y,size=11,color=INK):
        key=(str(value),size,tuple(color))
        image=self.text_cache.get(key)
        if image is None:
            if len(self.text_cache)>=256:self.text_cache.clear()
            image=self.fonts[size].render(key[0],False,color)
            self.text_cache[key]=image
        self.canvas.blit(image,(round(x),round(y)))
    def wrap(self,value,x,y,width=170,size=10,maxlines=5):
        line='';lines=0
        for c in value:
            if c=='\n' or self.fonts[size].size(line+c)[0]>width:
                self.text(line,x,y,size);y+=size+5;lines+=1;line=''
                if lines>=maxlines:return y
            if c!='\n':line+=c
        if line:self.text(line,x,y,size);y+=size+5
        return y
    def button(self,key,title,box,active=False):
        b=pygame.Rect(box);self.controls[key]=b
        rect(self.canvas,(125,145,94) if active else (228,207,164),b)
        pygame.draw.rect(self.canvas,(245,217,139) if b.collidepoint(self.mouse) else WOOD,b,1)
        self.text(title,b.x+4,b.y+3,10,(255,246,218) if active else INK)
    def command(self,key):
        w=self.world
        if key=='pause':self.paused=not self.paused
        elif key.startswith('speed:'):self.speed=int(key.split(':')[1]);self.paused=False
        elif key=='outside':self.scene.leave();self.follow=False;self.follow_question=False
        elif key=='house':self.scene.enter();self.follow_question=False
        elif key=='furniture':self.furniture_panel=not self.furniture_panel;self.panel=False;self.sound_panel=False
        elif key.startswith('decorate:'):
            _,kind=key.split(':',1)
            _,self.notice=w.place_decoration(kind)
        elif key=='panel':self.panel=not self.panel;self.sound_panel=False;self.furniture_panel=False
        elif key=='history':self.history_panel=not self.history_panel
        elif key=='audio':self.sound_panel=not self.sound_panel;self.panel=False;self.furniture_panel=False
        elif key=='follow':self.follow=not self.follow;self.asked=None
        elif key=='yes-follow':self.scene.enter();self.follow_question=False
        elif key=='no-follow':self.follow=False;self.follow_question=False
        elif key=='reset':self.scene.leave();self.scene.x=79;self.scene.y=14;self.scene.zoom=1.25;self.follow=False
        elif key.startswith('select:'):self.selected=int(key.split(':')[1]);self.panel=True;self.asked=None
        elif key.startswith('sound:') and self.audio:
            _,group,op=key.split(':');self.audio.manager.adjust(group,op)
        elif key in ('save','load'):
            try:
                if key=='save':w.save(self.savefile);self.notice='横視点版のセーブを保存しました。'
                else:
                    self.world=SideWorld.load(self.savefile);self.previous_places={};self.asked=None;self.notice='時間と住民の状態を復元しました。'
            except (OSError,ValueError,KeyError,TypeError) as error:self.notice='保存・読込：'+str(error)
    def handle(self,event):
        if event.type==pygame.QUIT:self.running=False
        elif event.type==pygame.KEYDOWN:
            key={pygame.K_SPACE:'pause',pygame.K_1:'speed:1',pygame.K_2:'speed:5',pygame.K_3:'speed:20',
                 pygame.K_F5:'save',pygame.K_F9:'load',pygame.K_TAB:'panel',pygame.K_a:'audio',
                 pygame.K_f:'follow',pygame.K_HOME:'reset',pygame.K_ESCAPE:'outside'}.get(event.key)
            if key:self.command(key)
        elif event.type==pygame.MOUSEMOTION:
            self.mouse=((event.pos[0]-self.offset[0])/self.factor,(event.pos[1]-self.offset[1])/self.factor)
            if self.drag and not self.scene.room:
                self.scene.x=max(12,min(180,self.scene.x-event.rel[0]/self.factor/(16*self.scene.zoom)))
                self.scene.y=max(8,min(23,self.scene.y-event.rel[1]/self.factor/(16*self.scene.zoom)));self.follow=False
        elif event.type==pygame.MOUSEWHEEL:self.scene.zoom_at(1.12**event.y)
        elif event.type==pygame.MOUSEBUTTONUP:self.drag=None
        elif event.type==pygame.MOUSEBUTTONDOWN:
            self.mouse=((event.pos[0]-self.offset[0])/self.factor,(event.pos[1]-self.offset[1])/self.factor)
            if event.button==1:
                for key,box in reversed(list(self.controls.items())):
                    if box.collidepoint(self.mouse):self.command(key);return
                for key,box in self.scene.hits.items():
                    if box.collidepoint(self.mouse):self.selected=key;self.panel=True;self.sound_panel=False;return
                if self.scene.house_hit and self.scene.house_hit.collidepoint(self.mouse):self.command('house');return
            if event.button in (1,2,3):self.drag=True
    def update(self,dt):
        if not self.paused:
            self.anim+=dt;self.accumulator+=dt*self.speed
            steps=min(80,int(self.accumulator/.25))
            if steps:
                if steps>1:self.world.step(steps-1)
                self.previous_places={a.id:dict(a.place,cell=list(a.place['cell'])) if 'cell' in a.place else dict(a.place) for a in self.world.agents}
                self.world.step()
            self.accumulator-=steps*.25
        if self.follow:
            a=self.world.agents[self.selected]
            zone=a.place['zone']
            if zone=='outside' and not self.scene.room:self.scene.x+=(a.place['x']-self.scene.x)*(1-math.exp(-dt*4))
            elif zone=='cabin' and not self.scene.room and self.asked!=(a.id,zone):
                self.follow_question=True;self.asked=(a.id,zone)
            elif zone=='outside':self.asked=None
        if self.audio:self.audio.update(self,dt)
    def place(self,a):
        current=a.place;previous=self.previous_places.get(a.id)
        if self.paused or not previous or previous['zone']!=current['zone']:return current
        alpha=max(0,min(1,self.accumulator/.25))
        if current['zone']=='outside':return dict(zone='outside',x=previous['x']*(1-alpha)+current['x']*alpha)
        return dict(zone='cabin',cell=[previous['cell'][i]*(1-alpha)+current['cell'][i]*alpha for i in (0,1)])
    def render(self):
        self.controls={};self.scene.draw(self)
        rect(self.canvas,CREAM,(0,0,640,40));linecolor=WOOD
        pygame.draw.line(self.canvas,linecolor,(0,39),(640,39))
        self.button('pause','再開' if self.paused else '停止',(4,3,36,18),self.paused)
        for i,speed in enumerate((1,5,20)):self.button('speed:'+str(speed),str(speed)+'倍',(44+i*32,3,30,18),not self.paused and self.speed==speed)
        self.button('save','保存 F5',(144,3,50,18));self.button('load','読込 F9',(198,3,50,18))
        self.button('panel','情報 Tab',(252,3,57,18),self.panel);self.button('audio','音 A',(313,3,40,18),self.sound_panel)
        self.button('follow','追従 F',(357,3,47,18),self.follow);self.button('reset','全景へ',(408,3,45,18))
        if self.scene.room:self.button('furniture','家具',(546,3,42,18),self.furniture_panel)
        if self.scene.room:self.button('outside','外へ戻る Esc',(459,3,84,18))
        h=self.world.hour();self.text(f'第{int((16+self.world.tick/100)//24)+1}日  {int(h):02}:{int(h%1*60):02}  '+label(self.world),8,24,10)
        self.text('ドラッグ：移動 ／ ホイール：拡大 ／ 家：室内 ／ 空白：停止',198,24,9)
        self.text(f'{self.fps:.0f} FPS',586,6,9)
        if self.panel:self.info()
        if self.sound_panel:self.sounds()
        if self.furniture_panel and self.scene.room:self.furniture_menu()
        if self.follow_question:
            rect(self.canvas,CREAM,(139,149,362,88));pygame.draw.rect(self.canvas,WOOD,(139,149,362,88),2)
            self.text(NAMES[self.selected]+'が小屋に入りました。室内へ追従しますか？',154,163,11)
            self.button('yes-follow','室内を観察する',(159,198,138,24));self.button('no-follow','屋外にとどまる',(320,198,138,24))
        rect(self.canvas,CREAM,(0,380,640,20));self.text(self.notice[:70],7,384,9)
        size=self.screen.get_size();self.factor=max(1,min(size[0]//640,size[1]//400))
        self.offset=((size[0]-640*self.factor)//2,(size[1]-400*self.factor)//2)
        scaled_size=(640*self.factor,400*self.factor)
        if self.scaled_canvas is None or self.scaled_canvas.get_size()!=scaled_size:
            self.scaled_canvas=pygame.transform.scale(self.canvas,scaled_size)
        else:
            pygame.transform.scale(self.canvas,scaled_size,self.scaled_canvas)
        if scaled_size[0] < size[0] or scaled_size[1] < size[1]:
            self.screen.fill((37,42,43))
        self.screen.blit(self.scaled_canvas,self.offset)
    def furniture_menu(self):
        bounds=(431,44,205,42+27*len(DECORATIONS))
        rect(self.canvas,CREAM,bounds)
        pygame.draw.rect(self.canvas,WOOD,bounds,1)
        self.text('家具を作って壁際に設置',439,51,11)
        self.text(f'快適さ {self.world.comfort()} / {MAX_ROOM_COMFORT}',439,68,10)
        for index,(kind,item) in enumerate(DECORATIONS.items()):
            y=85+index*27
            self.button('decorate:'+kind,item['name']+' 木材'+str(item['wood']),(439,y,151,22),kind in self.world.decorations)
            if kind in self.world.decorations:self.text('設置済',594,y+4,9)

    def info(self):
        w=self.world;a=w.agents[self.selected]
        rect(self.canvas,CREAM,(444,43,192,333));pygame.draw.rect(self.canvas,WOOD,(444,43,192,333),1)
        for i,name in enumerate(NAMES):self.button('select:'+str(i),name,(450+i*66,49,61,21),self.selected==i)
        self.button('history','状態' if self.history_panel else '履歴',(584,49,46,21),self.history_panel)
        if self.history_panel:
            y=80
            for event in reversed(a.history[-10:]):
                h=(16+event['tick']/100)%24
                y=self.wrap(f'{int(h):02}:{int(h%1*60):02} '+event['message'],452,y,172,9,2)+5
                if y>350:break
            return
        self.text('場所：'+('屋外' if a.place['zone']=='outside' else w.house['name']),452,78,10)
        if a.place['zone']=='cabin' and not self.scene.room:self.button('house','この住民の室内を見る',(452,96,171,20))
        action=(a.action or {}).get('kind','idle');self.text('行動：'+ACTION.get(action,'待機'),452,121,11)
        y=self.wrap(a.reason or '周囲を観察している',452,141,172,10,3)
        for i,(key,title) in enumerate((('hunger','空腹'),('fatigue','疲労'),('social','交流欲求'))):
            yy=191+i*16;self.text(title,452,yy,9)
            rect(self.canvas,(201,191,157),(503,yy+3,86,5));rect(self.canvas,(170,132,78),(503,yy+3,86*a.needs[key]/100,5))
        self.text('目標：'+a.goal,452,175,9)
        self.text('増築：'+str(w.project['progress'])+'/'+str(w.project['total']),452,242,10)
        self.text('共有 木'+str(w.stock['wood'])+' 石'+str(w.stock['stone'])+' 食'+str(w.stock['food']),452,259,9)
        self.text('判断候補（実Utility値）',452,277,9)
        for i,c in enumerate(a.decisions[:3]):self.text(ACTION.get(c['kind'],c['kind'])+' '+f"{c['score']:.2f}",452,291+i*12,9)
        if a.history:self.wrap('履歴：'+a.history[-1]['message'],452,334,171,9,2)
    def sounds(self):
        rect(self.canvas,CREAM,(408,44,228,329));pygame.draw.rect(self.canvas,WOOD,(408,44,228,329),1)
        self.text('静かな暮らしの音',418,54,14)
        if not self.audio:self.text('音声なしで実行中',418,80,10);return
        a=self.audio.manager
        for i,(key,title) in enumerate((('music','BGM'),('environment','環境音'),('effects','生活音'))):
            y=85+i*65;self.text(title+f" {a.prefs[key]*100:.0f}%",418,y,11)
            self.button('sound:'+key+':-','－',(418,y+22,30,20));self.button('sound:'+key+':+','＋',(454,y+22,30,20))
            self.button('sound:'+key+':mute','消音中' if a.prefs['muted'][key] else '消音',(492,y+22,64,20),a.prefs['muted'][key])
        self.wrap('世界共通BGM・曲間に無音\n朝 6–10／昼 10–18\n夕 18–22／夜 22–6\n実録ピアノ Meta (CC0)\n生活音 Meta/Oculus (CC BY 4.0)\n暖炉 PagDev・猫 Kerzoven (CC0)\n出典 AUDIO_CREDITS.md',418,286,207,9,7)
    def close(self):
        if self.audio:self.audio.close()
        pygame.quit()

def main():
    p=argparse.ArgumentParser(description='こもれびの谷：横視点の自律生活')
    p.add_argument('--load');p.add_argument('--save',default='sideview-save.json');p.add_argument('--seed',type=int,default=42)
    p.add_argument('--demo',action='store_true');p.add_argument('--headless',action='store_true');p.add_argument('--ticks',type=int,default=20000)
    p.add_argument('--smoke-frames',type=int,default=0);p.add_argument('--screenshot');p.add_argument('--no-audio',action='store_true')
    p.add_argument('--resident-skins', type=Path, metavar='DIR', help='住民スキンのフォルダー')
    args=p.parse_args()
    if args.ticks<0:p.error('--ticks は0以上を指定してください')
    try:w=SideWorld.load(args.load) if args.load else SideWorld(args.seed)
    except (OSError,ValueError,KeyError) as error:p.error(str(error))
    if args.demo and not args.load:
        for _ in range(5000):
            if w.kitchen['paid'] and 10<=w.kitchen['progress']<=20:break
            w.step()
    if args.headless:
        w.step(args.ticks);w.save(args.save);print(json.dumps(w.metrics,ensure_ascii=False));return
    resident_skins = None
    if args.resident_skins:
        from .resident_skins import ResidentSkins
        try:
            resident_skins = ResidentSkins.load(args.resident_skins)
        except ValueError as error:
            p.error(str(error))
    app=SideApp(w,args.save,not args.no_audio,resident_skins);clock=pygame.time.Clock();frames=0
    try:
        while app.running:
            dt=clock.tick(30)/1000
            for e in pygame.event.get():app.handle(e)
            app.update(dt);app.fps=clock.get_fps();app.render();pygame.display.flip();frames+=1
            if args.smoke_frames and frames>=args.smoke_frames:break
        if args.screenshot:
            path=Path(args.screenshot);path.parent.mkdir(parents=True,exist_ok=True);pygame.image.save(app.screen,str(path))
    finally:app.close()
if __name__=='__main__':main()
