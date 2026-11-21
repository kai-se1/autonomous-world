"""Native-window acceptance checks, natural simulation snapshots, and audio continuity."""
import json,sys,time,ctypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from autonomous_world.sideworld import SideWorld
from autonomous_world.sideview import SideApp
import pygame

def main():
    output=Path('verification/sideview');output.mkdir(parents=True,exist_ok=True)
    scenes=Path('screenshots/sideview');scenes.mkdir(parents=True,exist_ok=True)
    found={};w=SideWorld()
    for _ in range(10000):
        w.step()
        if 'construction' not in found and 45<w.project['progress']<100:found['construction']=SideWorld.load(snapshot(w,output/'construction-save.json'))
        if 'cooking' not in found and w.kitchen['paid'] and 10<=w.kitchen['progress']<=20:found['cooking']=SideWorld.load(snapshot(w,output/'cooking-save.json'))
        if 'sleeping' not in found and all((a.action or {}).get('kind')=='sleep' and tuple(a.place['cell'])==tuple(a.action['target']) for a in w.agents if w.inside(a)) and all(w.inside(a) for a in w.agents):
            found['sleeping']=SideWorld.load(snapshot(w,output/'sleeping-save.json'))
        if len(found)==3:break
    assert len(found)==3,found.keys()
    report=[]
    for name,world,room in [('outdoor',SideWorld(),False),('river',SideWorld(),False),('construction',found['construction'],False),('cooking',found['cooking'],True),('sleeping',found['sleeping'],True)]:
        app=SideApp(world,output/'review-save.json')
        if room:app.command('house')
        if name=='river':app.scene.x=99;app.scene.zoom=1.15
        app.paused=True;app.notice={'outdoor':'家をクリックすると室内を観察できます。','river':'渓谷の橋を歩いて渡れます。','construction':'実際の資材と作業で小屋を増築中。','cooking':'集めた食材で温かい料理を作っています。','sleeping':'夜は同じ小屋のベッドで休みます。'}[name]
        native_clock=pygame.time.Clock();intervals=[]
        hwnd=pygame.display.get_wm_info()['window'];ctypes.windll.user32.IsWindowVisible.argtypes=[ctypes.c_void_p]
        for frame in range(90):
            elapsed=native_clock.tick(30)/1000
            for event in pygame.event.get():app.handle(event)
            app.update(elapsed);app.fps=native_clock.get_fps();app.render();pygame.display.flip()
            if frame>20:intervals.append(elapsed)
        pygame.image.save(app.screen,str(scenes/(name+'.png')))
        director=app.audio.manager;track=director.schedule.current;count=director.schedule.count
        before=json.dumps(world.state(),sort_keys=True)
        if not room:
            app.command('house');app.render()
            app.command('outside');app.render()
        else:app.command('outside');app.render();app.command('house');app.render()
        assert before==json.dumps(world.state(),sort_keys=True)
        assert director.schedule.current==track and director.schedule.count==count
        app.command('save');app.command('load');app.update(.01)
        assert before==json.dumps(app.world.state(),sort_keys=True)
        assert app.audio.manager is director
        report.append(dict(scene=name,tick=world.tick,driver=pygame.display.get_driver(),
                           visible=bool(ctypes.windll.user32.IsWindowVisible(hwnd)),
                           fps=round(len(intervals)/sum(intervals),2),audio_errors=director.errors,
                           view_switch_readonly=True,save_load_exact=True,bgm_not_restarted=True))
        app.close()
    (output/'native.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)

def snapshot(world,path):world.save(path);return path
if __name__=='__main__':main()
