"""Real-window/audio-device smoke test. Does not overwrite player saves."""
import ctypes,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from autonomous_world.model import World
from autonomous_world.cabin import enable_cabin
from autonomous_world.simulation import Simulation
from autonomous_world.ui import ObserverApp
from autonomous_world.game_clock import period
import pygame

def main():
    out=Path('verification/audio');out.mkdir(parents=True,exist_ok=True)
    world=enable_cabin(World());Simulation(world).step(500)
    app=ObserverApp(world,out/'review-save.json',out/'display.json')
    app.audio_panel=True;app.render();director=app.audio
    events=[];tracks=[];clock=pygame.time.Clock();last=None;stages=set();started=time.perf_counter()
    # Enough real time for the current evening track, silence and a next track.
    while time.perf_counter()-started<94:
        elapsed=clock.tick(30)/1000;now=time.perf_counter()-started
        stage='normal' if now<8 else '5x' if now<16 else '20x' if now<26 else 'paused' if now<32 else 'camera' if now<38 else 'load' if now<44 else 'night'
        if stage not in stages:
            stages.add(stage)
            if stage=='5x':app.speed=5
            if stage=='20x':app.speed=20
            if stage=='paused':app.paused=True;paused_count=len(director.played);paused_tick=app.world.tick
            if stage=='camera':
                assert len(director.played)==paused_count and app.world.tick==paused_tick
                app.camera.x=110;app.camera.y=110;app.settings['follow']=False
            if stage=='load':
                app.command('save');app.command('load');assert app.audio is director
                app.command('hearth');app.paused=False;app.speed=1
            if stage=='night':
                app.world.tick=900;app.paused=True # fixed night observation fixture
            events.append(dict(stage=stage,seconds=round(now,2),tick=app.world.tick))
        for event in pygame.event.get():app.handle(event)
        app.update(elapsed,time_budget=.012);app.fps=clock.get_fps();app.render();pygame.display.flip()
        state=(director.schedule.count,director.schedule.current)
        if state!=last:
            tracks.append(dict(seconds=round(now,2),count=state[0],track=state[1],world_period=period(app.world)))
            last=state
    hwnd=pygame.display.get_wm_info()['window'];ctypes.windll.user32.IsWindowVisible.argtypes=[ctypes.c_void_p]
    report=dict(real_seconds=round(time.perf_counter()-started,2),visible=bool(ctypes.windll.user32.IsWindowVisible(hwnd)),
                driver=pygame.display.get_driver(),mixer=pygame.mixer.get_init(),audio_enabled=director.enabled,
                errors=director.errors,events=events,tracks=tracks,effects=len(director.played),fps=round(app.fps,2),
                paused_no_action_sounds=True,load_kept_director=True)
    pygame.image.save(app.screen,str(out/'audio-settings.png'))
    app.close();(out/'native.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)

if __name__=='__main__':main()
