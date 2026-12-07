"""Optional local PNG sprite sheets for the two side-view residents."""
from pathlib import Path
import struct

import pygame

POSES = ('idle', 'move', 'rest', 'sleep', 'eat', 'cook', 'greet',
         'explore', 'gather', 'build', 'plan_build')
DIRECTIONS = ('down', 'left', 'right', 'up')
FRAME_SIZE = (32, 48)
SHEET_SIZE = (128, 192)
MAX_BYTES = 1024 * 1024


class ResidentSkins:
    """Discover fixed filenames only. Missing poses retain the built-in art."""

    def __init__(self, frames):
        self.frames = frames

    @classmethod
    def load(cls, folder):
        root = Path(folder)
        if not root.is_dir():
            raise ValueError(f'住民スキンのフォルダーが見つかりません: {root}')
        frames = {}
        for actor in range(2):
            for pose in POSES:
                path = root / f'{actor}-{pose}.png'
                if not path.is_file():
                    continue
                try:
                    sheet = _read_sheet(path)
                except (OSError, ValueError, pygame.error) as error:
                    raise ValueError(f'{path.name}: {error}') from error
                width, height = FRAME_SIZE
                for row, direction in enumerate(DIRECTIONS):
                    for frame in range(4):
                        frames[(actor, pose, direction, frame)] = sheet.subsurface(
                            (frame * width, row * height, width, height))
        if not frames:
            raise ValueError(f'住民スキンのPNGがありません: {root}')
        return cls(frames)

    def frame(self, actor, pose, direction, frame):
        return self.frames.get((actor, pose, direction, frame % 4))


def _read_sheet(path):
    with path.open('rb') as source:
        header = source.read(26)
        if (len(header) != 26 or header[:8] != b'\x89PNG\r\n\x1a\n'
                or header[12:16] != b'IHDR'
                or struct.unpack('>II', header[16:24]) != SHEET_SIZE
                or header[25] != 6):
            raise ValueError('128×192のRGBA PNGが必要です')
        source.seek(0, 2)
        if source.tell() > MAX_BYTES:
            raise ValueError('PNGは1 MiB以内にしてください')
        source.seek(0)
        # Pass the open stream so the decoded data is the file we validated.
        return pygame.image.load(source, path.name)
