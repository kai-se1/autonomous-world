"""Run from the repository root with both SDL drivers set to dummy."""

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
from autonomous_world.sideworld import SideWorld


def main():
    if any(os.environ.get(name) != "dummy" for name in ("SDL_VIDEODRIVER", "SDL_AUDIODRIVER")):
        raise SystemExit("Set SDL_VIDEODRIVER and SDL_AUDIODRIVER to dummy before measuring.")

    with winreg.OpenKey(
        winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
    ) as cpu_key:
        cpu = winreg.QueryValueEx(cpu_key, "ProcessorNameString")[0].strip()

    seed = 42
    duration_seconds = 15
    warmup_seconds = 2
    fps_cap = 30
    threshold_ms = 33.4
    world = SideWorld(seed)
    app = SideApp(world)
    try:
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
            "scene": "outdoor",
            "camera_center": [app.scene.x, app.scene.y],
            "residents": len(world.agents),
            "zoom": app.scene.zoom,
            "seed": seed,
            "simulation_speed": app.speed,
            "duration_seconds": duration_seconds,
            "warmup_seconds": warmup_seconds,
            "fps_cap": fps_cap,
        }
        assert not app.scene.room and not app.paused
        assert (app.screen.get_size(), len(world.agents), app.scene.zoom) == ((1280, 800), 2, 1.25)
        assert pygame.display.get_driver() == "dummy"

        clock = pygame.time.Clock()
        start = previous = time.perf_counter()
        samples = []
        while True:
            elapsed = clock.tick(fps_cap) / 1000
            for event in pygame.event.get():
                app.handle(event)
            app.update(elapsed)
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
            "command": "python.exe tools/measure_fps_distribution.py",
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
    output = Path("verification/fps-distribution.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
