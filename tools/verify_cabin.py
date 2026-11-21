"""Native-window cutaway captures; fixed-step, unattended cabin audit."""
import json,sys,time,ctypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from autonomous_world.model import World
from autonomous_world.cabin import enable_cabin
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save,load

def main():
    out=Path('verification/cabin');out.mkdir(parents=True,exist_ok=True)
    shots=Path('screenshots/cabin');shots.mkdir(parents=True,exist_ok=True)
    existing=out/'long-run-save.json'
    resume='--snapshots-only' in sys.argv
    w=load(existing) if resume else enable_cabin(World());sim=Simulation(w);started=time.perf_counter()
    maximum=0
    for _ in range(0 if resume else 200):
        sim.step(100)
        people=[r for r in w.hearth.residents.values() if r['inside']]
        assert len({tuple(r['pos']) for r in people})==len(people)
        assert all(r['wait']<80 for r in people)
        assert all(w.walkable(a.pos) for a in w.agents)
        assert all(v>=0 for a in w.agents for v in a.inventory.values())
        assert all(0<=r['amount']<=r['capacity'] for r in w.resources.values())
        maximum=max(maximum,len(people))
    save(w,out/'long-run-save.json');restored=load(out/'long-run-save.json')
    assert json.dumps(restored.state(),sort_keys=True)==json.dumps(w.state(),sort_keys=True)
    report=dict(ticks=w.tick,seconds=None if resume else round(time.perf_counter()-started,2),maximum_inside=None if resume else maximum,
                pets=len(w.hearth.pets),save_roundtrip=True,windows=[])
    if '--headless-only' in sys.argv:
        if (out/'audit.json').exists():report['windows']=json.loads((out/'audit.json').read_text())['windows']
        (out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        print(json.dumps(report),flush=True)
        return
    import pygame
    from autonomous_world.ui import ObserverApp
    for target,label in ((500,'normal-cutaway'),(900,'night-cutaway')):
        w=enable_cabin(World());Simulation(w).step(target)
        save(w,out/(label+'-save.json'))
        app=ObserverApp(w,out/'review-save.json',out/'display.json')
        app.selected=0;app.alpha=1.;app.render()
        clock=pygame.time.Clock();samples=[]
        for frame in range(120):
            dt=clock.tick(30)/1000
            for event in pygame.event.get():app.handle(event)
            app.update(dt,time_budget=.012);app.fps=clock.get_fps();app.render();pygame.display.flip()
            if frame>20:samples.append(dt)
        pygame.image.save(app.screen,str(shots/(label+'.png')))
        hwnd=pygame.display.get_wm_info().get('window')
        ctypes.windll.user32.IsWindowVisible.argtypes=[ctypes.c_void_p]
        report['windows'].append(dict(scene=label,fps=round(len(samples)/sum(samples),2),
            zoom=app.camera.zoom,visible=bool(ctypes.windll.user32.IsWindowVisible(hwnd)),
            driver=pygame.display.get_driver(),audio_enabled=app.audio.enabled,audio_errors=app.audio.errors,
            residents=sum(w.hearth.inside(a) for a in w.agents),draw_ms=round(app.draw_ms,2)))
        app.close()
    (out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)

if __name__=='__main__':main()
