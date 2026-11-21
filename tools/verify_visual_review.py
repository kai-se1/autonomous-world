import os,sys,json,time,argparse
parser=argparse.ArgumentParser()
parser.add_argument("--snapshots-only",action="store_true")
args=parser.parse_args()
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['SDL_AUDIODRIVER']='dummy'
import pygame
from autonomous_world.construction import new_world
from autonomous_world.simulation import Simulation
from autonomous_world.ui import ObserverApp
from autonomous_world.persistence import save
out=Path('verification/visual-review');out.mkdir(parents=True,exist_ok=True)
shots=Path('screenshots/visual-review');shots.mkdir(parents=True,exist_ok=True)
reports=[]
for ticks in (0,300,1000):
    world=new_world();Simulation(world).step(ticks)
    app=ObserverApp(world,settings_path=out/'display.json')
    clock=pygame.time.Clock();samples=[]
    import ctypes
    ctypes.windll.user32.IsWindowVisible.argtypes=[ctypes.c_void_p]
    visible=bool(ctypes.windll.user32.IsWindowVisible(pygame.display.get_wm_info()['window']))
    for frame in range(120):
        dt=clock.tick(30)/1000
        for event in pygame.event.get():app.handle(event)
        # Hold real autonomous snapshots still for a repeatable visual comparison.
        app.animation_time+=dt
        app.fps=clock.get_fps();app.render();pygame.display.flip()
        if frame>=30:samples.append(dt)
    pygame.image.save(app.screen,str(shots/f'normal-{ticks:04d}.png'))
    reports.append(dict(tick=ticks,driver=pygame.display.get_driver(),window_visible=visible,zoom=app.camera.zoom,horizontal_tiles=app.viewport.width/app.camera.zoom,vertical_tiles=app.viewport.height/app.camera.zoom,sprite_pixels=[app.camera.zoom,app.camera.zoom*1.5],camera=[app.camera.x,app.camera.y],visible_residents=len(app.renderer.hitboxes),visible_buildings=len(app.renderer.building_boxes),fps=len(samples)/sum(samples),draw_ms=app.draw_ms))
    if ticks==300:
        pygame.image.save(app.screen,str(shots/'construction-normal.png'))
        app.tab='buildings';app.render();pygame.display.flip();pygame.image.save(app.screen,str(shots/'construction-detail.png'))
        save(world,out/'snapshot.json')
    app.close()
(out/'windows.json').write_text(json.dumps(reports,indent=2),encoding='utf8')
print(json.dumps(reports),flush=True)
if args.snapshots_only:sys.exit(0)
world=new_world();started=time.perf_counter();Simulation(world).step(20000)
assert all(world.walkable(a.pos) for a in world.agents)
assert all(r['amount']>=0 for r in world.resources.values())
assert all(n>=0 for a in world.agents for n in a.inventory.values())
save(world,out/'long-run.json')
report=dict(ticks=world.tick,agents=len(world.agents),projects=len(world.village.projects),completed=sum(p['status']=='complete' for p in world.village.projects.values()),elapsed_seconds=time.perf_counter()-started,checks='walkable positions; nonnegative resources and inventory')
(out/'long-run-report.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
