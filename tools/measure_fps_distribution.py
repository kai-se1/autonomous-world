"""Run from the repository root with both SDL drivers set to dummy."""

import argparse
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

import pygame
import winreg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from autonomous_world.sideview import SideApp
from autonomous_world.sideworld import DECORATIONS, SideWorld


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scenes = parser.add_mutually_exclusive_group()
    scenes.add_argument("--interior", action="store_true", help="Measure the furnished night interior without an FPS cap.")
    scenes.add_argument("--waterfall", action="store_true", help="Measure the outdoor ravine without an FPS cap.")
    parser.add_argument("--fps-cap", type=int, help="Override the frame cap (0 disables the cap).")
    parser.add_argument("--output", type=Path, default=Path("verification/fps-distribution.json"))
    args = parser.parse_args()
    if any(os.environ.get(name) != "dummy" for name in ("SDL_VIDEODRIVER", "SDL_AUDIODRIVER")):
        raise SystemExit("Set SDL_VIDEODRIVER and SDL_AUDIODRIVER to dummy before measuring.")

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
    ) as cpu_key:
        cpu = winreg.QueryValueEx(cpu_key, "ProcessorNameString")[0].strip()

    seed = 42
    duration_seconds = 15
    warmup_seconds = 2
    fps_cap = 0 if args.interior or args.waterfall else 30
    if args.fps_cap is not None:
        if args.fps_cap < 0:
            parser.error("--fps-cap must be nonnegative")
        fps_cap = args.fps_cap
    threshold_ms = 33.4
    world = SideWorld(seed)
    app = SideApp(world)
    try:
        if args.waterfall:
            app.scene.x, app.scene.y = 99, 21
        if args.interior:
            world.tick = 700
            world.decorations = list(DECORATIONS)
            for actor, cell in zip(world.agents, ((4, 1), (3, 4))):
                actor.place = dict(zone="cabin", cell=list(cell))
            app.command("house")
            app.paused = True
        conditions = {
            "os": platform.platform(),
            "cpu": cpu,
            "python": platform.python_version(),
            "pygame": pygame.version.ver,
            "sdl": pygame.get_sdl_version(),
            "video_driver": pygame.display.get_driver(),
            "audio_driver": os.environ["SDL_AUDIODRIVER"],
            "audio_mixer_initialized": pygame.mixer.get_init() is not None,
            "resolution": app.screen.get_size(),
            "scene": ("furnished night interior" if args.interior
                      else "outdoor waterfall" if args.waterfall else "outdoor"),
            "camera_center": [app.scene.x, app.scene.y],
            "residents": len(world.agents),
            "zoom": app.scene.zoom,
            "seed": seed,
            "simulation_speed": app.speed,
            "duration_seconds": duration_seconds,
            "warmup_seconds": warmup_seconds,
            "fps_cap": fps_cap,
        }
        if args.interior:
            conditions.update(world_tick=world.tick, paused=app.paused, fire_lit=world.fire["lit"])
        assert app.scene.room == app.paused == args.interior
        assert (app.screen.get_size(), len(world.agents), app.scene.zoom) == (
            (1280, 800), 2, 1.45 if args.interior else 1.25
        )
        assert pygame.display.get_driver() == "dummy"

        clock = pygame.time.Clock()
        start = previous = time.perf_counter()
        samples = []
        while True:
            elapsed = clock.tick(fps_cap) / 1000
            for event in pygame.event.get():
                app.handle(event)
            app.update(elapsed)
            if args.interior:
                app.anim += elapsed
            app.fps = clock.get_fps()
            app.render()
            pygame.display.flip()
            completed = time.perf_counter()
            if completed - start > duration_seconds:
                break
            if previous - start >= warmup_seconds:
                samples.append((completed - previous) * 1000)
            previous = completed
    finally:
        app.close()

    percentiles = statistics.quantiles(samples, n=100, method="inclusive")
    report = {
        "conditions": conditions,
        "method": {
            "script": "tools/measure_fps_distribution.py",
            "command": "python.exe tools/measure_fps_distribution.py " + " ".join(sys.argv[1:]),
            "interval": "perf_counter between consecutive returns from display.flip, including Clock.tick wait",
            "sampling_window": "Only complete intervals inside seconds 2 through 15 of one run",
            "percentile_method": "statistics.quantiles, inclusive linear interpolation",
            "display_note": "Dummy video uses a software surface without native window presentation.",
        },
        "sample_count": len(samples),
        "mean_ms": statistics.mean(samples),
        "p95_ms": percentiles[94],
        "p99_ms": percentiles[98],
        "max_ms": max(samples),
        "threshold_ms": threshold_ms,
        "frames_over_threshold": sum(sample > threshold_ms for sample in samples),
        "frame_times_ms": samples,
    }
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
