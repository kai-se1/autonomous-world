# Independent Autonomous World

This is the standalone 2D life simulator. The original Minecraft project was not moved or changed.

## Orca

- Repository folder: <project-directory>
- Base branch: main
- Choose this folder, not <other-project-directory>.
- This repository is local only; no remote is configured.

## Start on this PC

Double-click run-cozy-demo.bat for the populated cabin demo, or run.bat for a new world.
Press A in the game to adjust music, environment, and action sound volumes.

The copied .runtime folder supplies Python and Pygame locally. Its python311._pth uses a relative project path, so it cannot import the original Minecraft folder by mistake.

.runtime is intentionally not committed. On a fresh Git checkout/worktree, install Python 3.11+ and run:

    python -m pip install -r requirements.txt
    python -m autonomous_world.sideview

Or use a project-specific virtual environment. Each fresh checkout needs its own dependencies; Git does not carry the local runtime.

## Data policy

All original files were copied, including saves and verification records. Local settings, saves, runtime, caches, generated verification logs and screenshots are ignored by Git. The distributable cabin demo save, two reference screenshots, required audio assets and licenses are tracked. No uploads or remote configuration were performed.
