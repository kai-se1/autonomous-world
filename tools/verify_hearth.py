"""Real-window, living/sleeping captures and an unattended 20,000 tick audit."""
import json
import os
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['SDL_AUDIODRIVER']='dummy'
from autonomous_world.construction import new_world
from autonomous_world.hearth import enable_hearth
from autonomous_world.simulation import Simulation
from autonomous_world.persistence import save,load


def audit(snapshots_only=False,long_only=False):
    import ctypes
    import pygame
    from autonomous_world.ui import ObserverApp
    output=Path('verification/hearth');output.mkdir(parents=True,exist_ok=True)
    shots=Path('screenshots/hearth');shots.mkdir(parents=True,exist_ok=True)
    report=[]
    scenes=() if long_only else ((350,'living'),(500,'dozing'),(900,'sleeping'))
    for target,label in scenes:
        world=enable_hearth(new_world());Simulation(world).step(target)
        save(world,output/f'{label}-save.json')
        app=ObserverApp(world,output/'review-save.json',output/'display.json')
        app.room_view=True;app.selected=0
        clock=pygame.time.Clock();intervals=[];draw=[]
        visible=None
        if os.name=='nt':
            ctypes.windll.user32.IsWindowVisible.argtypes=[ctypes.c_void_p]
            visible=bool(ctypes.windll.user32.IsWindowVisible(pygame.display.get_wm_info()['window']))
        for frame in range(150):
            dt=clock.tick(30)/1000
            for event in pygame.event.get():app.handle(event)
            app.update(dt,time_budget=.012)
            app.fps=clock.get_fps();app.render();pygame.display.flip()
            if frame>=30:intervals.append(dt);draw.append(app.draw_ms)
        pygame.image.save(app.screen,str(shots/f'{label}.png'))
        # Actual selected-resident following, outside/inside switching and load.
        app.command('toggle:follow');app.update(0);app.render()
        app.command('save');app.command('load');app.render()
        report.append(dict(scene=label,tick=world.tick,driver=pygame.display.get_driver(),visible=visible,
                           residents=sum(world.hearth.inside(a) for a in world.agents),
                           pets=[dict(kind=p['kind'],pose=p['pose'],host=p['host']) for p in world.hearth.pets],
                           fps=len(intervals)/sum(intervals),average_draw_ms=sum(draw)/len(draw)))
        app.close()
    if report:
        (output/'windows.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        print(json.dumps(report),flush=True)
    if snapshots_only:
        return
    world=enable_hearth(new_world());sim=Simulation(world);start=time.perf_counter()
    max_people=0;max_wait=0;asleep=0;still=0;max_still=0
    for chunk in range(200):
        sim.step(100)
        people=[r for r in world.hearth.residents.values() if r['inside']]
        assert len({tuple(r['pos']) for r in people})==len(people)
        assert len({r['seat'] for r in people})==len(people)
        assert all(world.walkable(a.pos) for a in world.agents)
        assert all(0<=r['amount']<=r['capacity'] for r in world.resources.values())
        assert all(v>=0 for a in world.agents for v in a.inventory.values()) and world.hearth.pantry>=0
        assert all(0<=v<=100 for a in world.agents for v in a.needs.values())
        assert all(r['wait']<50 for r in people)
        if world.hearth.pets and all(p['pose']!='walk' for p in world.hearth.pets):
            assert all(sum((a['pos'][i]-b['pos'][i])**2 for i in (0,1))>.36
                       for a in world.hearth.pets for b in world.hearth.pets if a['id']!=b['id'])
        max_wait=max(max_wait,max((r['wait'] for r in people),default=0))
        max_people=max(max_people,len(people))
        asleep=max(asleep,sum(r['phase']=='sleep' for r in people))
        still=still+100 if len(people)>=8 and all(r['phase']!='room_walk' for r in people) else 0
        max_still=max(max_still,still)
    save(world,output/'long-run-save.json');restored=load(output/'long-run-save.json')
    assert json.dumps(world.state(),sort_keys=True)==json.dumps(restored.state(),sort_keys=True)
    result=dict(ticks=world.tick,elapsed_seconds=time.perf_counter()-start,max_occupants=max_people,
                max_sleeping_together=asleep,max_wait_checks=max_wait,
                sampled_quiet_streak_ticks=max_still,entries=world.hearth.entries,
                invariants='positions and leases unique; resources/food nonnegative; valid needs and outdoor positions; no stalled indoor paths; v3 exact reload')
    (output/'long-run.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--snapshots-only',action='store_true')
    parser.add_argument('--long-only',action='store_true')
    args=parser.parse_args()
    audit(args.snapshots_only,args.long_only)
