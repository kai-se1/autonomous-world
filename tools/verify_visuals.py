"""Repeatable real-window/dummy visual check and measured frame pacing.

Run from project root. The default opens a real Pygame window. Pass --dummy
only in CI. No synthetic AI actions are introduced into the live world.
"""
import argparse
import os
import json
import time
import platform
import hashlib
from pathlib import Path


def atlas(directory):
    import pygame
    from autonomous_world.pixelart import person, icon
    from autonomous_world.presentation import LABEL, name
    sheet = pygame.Surface((1150,950))
    sheet.fill((248,238,210))
    font = pygame.font.SysFont('meiryo,yugothic,msgothic',17)
    ink = (78,66,51)
    sheet.blit(font.render('Original resident animation atlas / 4 frames',False,ink),(24,15))
    for i in range(10):
        x = 26+i*110
        sheet.blit(pygame.transform.scale(person(i,'idle','down',0,'normal'),(64,96)),(x,55))
        sheet.blit(font.render(name(i),False,ink),(x,153))
    actions = ('idle','move','gather','eat','rest','greet','explore')
    for row,active in enumerate(actions):
        y = 205+row*99
        sheet.blit(font.render(LABEL[active],False,ink),(25,y+28))
        for frame in range(4):
            pic = person(row,active,'down',frame,'sleepy' if active=='rest' else 'happy' if active=='greet' else 'normal')
            sheet.blit(pygame.transform.scale(pic,(48,72)),(125+frame*77,y))
        sheet.blit(pygame.transform.scale(icon(active),(32,32)),(455,y+24))
    for row,direction in enumerate(('up','down','left','right')):
        y = 210+row*122
        sheet.blit(font.render('walk / '+direction,False,ink),(610,y+18))
        for f in range(4):
            sheet.blit(pygame.transform.scale(person(2,'move',direction,f),(48,72)),(775+f*80,y))
    for j,mood in enumerate(('normal','happy','hungry','sleepy')):
        x = 610+j*130
        sheet.blit(font.render(mood,False,ink),(x,745))
        sheet.blit(pygame.transform.scale(person(0,'idle','down',0,mood),(64,96)),(x,780))
    pygame.image.save(sheet,str(Path(directory,'03-animation-atlas.png')))


def benchmark(speed, frames, output, screenshots, zoom=None, overview=False):
    import pygame
    from autonomous_world.model import World
    from autonomous_world.ui import ObserverApp
    app = ObserverApp(World(),settings_path=str(Path(output,'benchmark-settings.json')))
    app.speed = speed
    app.settings.update(icons=True,bubbles=True,names=True,fps=True,logs=True,follow=True)
    if zoom is not None:
        app.camera.zoom = zoom
    if overview:
        app.toggle_overview()
    app.render()
    pygame.display.flip()
    if speed == 1 and not overview:
        pygame.image.save(app.screen,str(Path(screenshots,'00-initial-close.png')))
    clock = pygame.time.Clock()
    work,draw,intervals = [],[],[]
    visibility = None
    wm = pygame.display.get_wm_info()
    if os.name == 'nt' and 'window' in wm:
        import ctypes
        ctypes.windll.user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        visibility = bool(ctypes.windll.user32.IsWindowVisible(wm['window']))
    last = time.perf_counter()
    for frame in range(frames):
        elapsed = clock.tick(30)/1000
        current = time.perf_counter()
        interval = current-last
        last = current
        started = time.perf_counter()
        for event in pygame.event.get():
            app.handle(event)
        if not app.running:
            break
        app.update(elapsed,time_budget=.012)
        app.fps = clock.get_fps()
        app.render()
        pygame.display.flip()
        bubble_path = Path(screenshots,'06-live-bubbles.png')
        if app.last_bubbles and not bubble_path.exists():
            pygame.image.save(app.screen,str(bubble_path))
        if frame >= 30:
            intervals.append(interval)
            work.append((time.perf_counter()-started)*1000)
            draw.append(app.draw_ms)
    prefix = 'dummy' if pygame.display.get_driver() == 'dummy' else 'window'
    suffix = '-overview' if overview else ''
    app.tab = 'status'
    app.render()
    pygame.display.flip()
    pygame.image.save(app.screen,str(Path(screenshots,f'04-{prefix}{suffix}-{speed}x.png')))
    if speed == 1 and not overview:
        for tab in ('history','utility','residents'):
            app.tab = tab
            app.render()
            pygame.image.save(app.screen,str(Path(screenshots,f'05-{tab}.png')))
        atlas(screenshots)
    ordered = sorted(work)
    report = dict(speed=speed,frames=frame+1,measured_frames=len(work),
                  average_fps=round(len(intervals)/sum(intervals),2),
                  average_work_ms=round(sum(work)/len(work),3),
                  p95_work_ms=round(ordered[int(len(ordered)*.95)],3),
                  average_draw_ms=round(sum(draw)/len(draw),3),
                  driver=pygame.display.get_driver(),window_visible=visibility,
                  window_size=list(app.screen.get_size()),zoom=app.camera.zoom,
                  ticks=app.world.tick,visible_tiles=app.renderer.visible_tiles,
                  horizontal_tiles=round(app.viewport.width/app.camera.zoom,2),
                  view='overview' if overview else 'detail',
                  scaled_cache=len(app.renderer.art.scaled),python=platform.python_version(),
                  pygame=pygame.version.ver,platform=platform.platform())
    Path(output,f'{prefix}{suffix}-{speed}x.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)
    app.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dummy',action='store_true')
    parser.add_argument('--frames',type=int,default=330)
    parser.add_argument('--speeds',type=int,nargs='+',default=[1,5,20])
    parser.add_argument('--output',default='verification/v4-stage1')
    parser.add_argument('--screenshots',default='screenshots/v4-stage1')
    parser.add_argument('--zoom',type=int,choices=range(16,97,4))
    parser.add_argument('--overview',action='store_true')
    args = parser.parse_args()
    if args.frames < 40:
        parser.error('Use at least 40 frames for warmup and measurement')
    if args.dummy:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
    os.environ['SDL_AUDIODRIVER'] = 'dummy'
    Path(args.screenshots).mkdir(parents=True,exist_ok=True)
    Path(args.output).mkdir(parents=True,exist_ok=True)
    for speed in args.speeds:
        benchmark(speed,args.frames,args.output,args.screenshots,args.zoom,args.overview)
    # Confirm that every simulation core file is byte-for-byte unchanged.
    baseline = Path(args.output,'baseline-hashes.json')
    if not baseline.exists():
        baseline = Path('verification/core-hashes-baseline.json')
    original = json.loads(baseline.read_text())
    check = {f:hashlib.sha256(Path('autonomous_world',f).read_bytes()).hexdigest() == digest for f,digest in original.items()}
    Path(args.output,'core-unchanged.json').write_text(json.dumps(check,indent=2),encoding='utf8')
    assert all(check.values()),check


if __name__ == '__main__':
    main()
