"""Original 48px owl sprites for the Pygame prototype; no external assets.

Regenerate the RGBA atlases with: python fukurou_sprite_art.py --generate
Columns 0-3 are subtle idle wing/feather motion. Rows are open, blink, happy.
"""
from pathlib import Path
import argparse
import pygame as pg

CELL = 48
ROOT = Path(__file__).resolve().parent / "assets" / "fukurou"
STAGES = ("chick", "adult")
EXPRESSIONS = ("open", "blink", "happy")
INK = (60, 42, 53)
DEEP = (91, 59, 62)
RUST = (150, 94, 77)
RUST_LIGHT = (192, 128, 92)
WARM = (222, 165, 111)
CREAM = (247, 223, 176)
GOLD = (244, 180, 89)
HIGHLIGHT = (255, 241, 206)
NIGHT = (37, 29, 44)


def paint(stage, step, expression):
    """One native pixel-art frame. Baseline is y=44 in both life stages."""
    s = pg.Surface((CELL, CELL), pg.SRCALPHA)
    adult = stage == "adult"
    flap = (0, -1, -2, -1)[step]
    brow = 0 if adult else 3
    bob = (0, 0, -1, 0)[step]

    def e(color, x, y, w, h):
        pg.draw.ellipse(s, color, (x, y, w, h))

    def p(color, *points):
        pg.draw.polygon(s, color, points)

    def l(color, *points):
        pg.draw.lines(s, color, False, points, 1)

    def px(color, x, y):
        s.set_at((x, y), color)

    # Small claws anchor both silhouettes to the same line.
    for x in (16, 27):
        p(INK, (x, 38), (x+6, 38), (x+7, 43), (x+4, 44),
          (x+3, 43), (x+1, 44), (x-1, 43))
        l(GOLD, (x, 42), (x+2, 41), (x+5, 42))
    if adult:
        p(INK, (14, 31), (32, 30), (34, 42), (30, 43), (22, 40),
          (16, 42), (12, 40))
        e(INK, 8, 12, 32, 30)
        e(RUST, 9, 13, 30, 27)
        e(WARM, 13, 20, 22, 19)
        e(CREAM, 15, 21, 18, 15)
    else:
        e(INK, 9, 16, 30, 25)
        e(WARM, 10, 17, 28, 23)
        e(CREAM, 14, 24, 20, 15)
        for x,y in ((13,22),(34,23),(11,27),(35,28),(14,33),(31,34)):
            l(HIGHLIGHT, (x,y), (x+2,y), (x+1,y+1))
    for side in (-1, 1):
        def w(color, *points):
            p(color, *((24 + side*x, y) for x,y in points))
        w(INK, (11,23), (16,20+flap), (21 if adult else 17,25+flap),
          (20 if adult else 16,34+flap), (15,38+flap), (10,32))
        w(DEEP if adult else RUST, (12,24), (16,22+flap),
          (20 if adult else 16,26+flap), (18 if adult else 15,33+flap),
          (15,36+flap), (12,31))
        for y in ((26,30,33) if adult else (27,31)):
            l(RUST_LIGHT if adult else WARM, (24+side*13,y+flap),
              (24+side*16,y-1+flap))
    for i,(x,y) in enumerate(((19,29),(26,29),(17,33),(23,34),(29,33),(23,38))):
        if adult or i < 2:
            l(RUST_LIGHT if adult else WARM,(x,y),(x+1,y+1),(x+2,y))

    # Head: distinct rounded fluff versus peaked ear tufts and a cheek ruff.
    t = bob+brow
    if adult:
        p(INK, (7,17+t),(6,4+t),(15,8+t),(24,6+t),(32,8+t),
          (40,4+t),(39,16+t),(41,24+t),(35,29+t),(24,33+t),
          (12,29+t),(6,24+t))
        p(RUST, (8,6+t),(15,10+t),(24,8+t),(32,10+t),(38,6+t),
          (38,18+t),(39,23+t),(34,27+t),(24,31+t),(13,27+t),(8,23+t))
        l(RUST_LIGHT, (9,8+t),(12,13+t),(15,13+t))
        l(WARM, (15,11+t),(23,9+t),(29,10+t))
    else:
        p(INK, (9,15+t),(12,9+t),(18,7+t),(21,5+t),(24,7+t),
          (29,6+t),(33,9+t),(37,10+t),(40,16+t),(39,24+t),
          (35,28+t),(24,31+t),(14,29+t),(9,25+t),(7,20+t))
        p(WARM, (10,16+t),(13,10+t),(18,9+t),(21,7+t),(24,9+t),
          (29,8+t),(35,11+t),(38,16+t),(38,23+t),(34,27+t),
          (24,29+t),(14,27+t),(10,24+t),(9,20+t))
        l(HIGHLIGHT, (13,12+t),(17,11+t),(20,12+t))
        l(CREAM, (25,10+t),(28,9+t),(32,11+t))
    for x in (10, 24):
        e(CREAM, x, 13+t, 14, 13)
    p(CREAM, (13,21+t),(24,16+t),(35,21+t),(31,26+t),(24,29+t),(17,26+t))
    for side in (-1, 1):
        x = 24 + side*(7 if adult else 6)
        y = 19+t
        if expression == "open":
            e(INK,x-4,y-4,9,9)
            e(GOLD,x-3,y-3,7,7)
            e(NIGHT,x-2,y-2,5,5)
            px(HIGHLIGHT,x-1,y-1)
        elif expression == "blink":
            l(INK,(x-3,y),(x-1,y+1),(x+1,y+1),(x+3,y))
        else:
            l(INK,(x-3,y+1),(x-2,y-1),(x+1,y-1),(x+3,y+1))
        if not adult:
            l((220, 143, 126),(x+side*4,y+4),(x+side*5,y+4))
    p(INK, (21,22+t),(24,20+t),(27,22+t),(24,26+t))
    p(GOLD, (22,22+t),(24,21+t),(26,22+t),(24,25+t))
    px(HIGHLIGHT, 23, 22+t)
    return s


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / (stage + ".png") for stage in STAGES]
    if any(path.exists() for path in paths):
        raise FileExistsError("Use an empty output folder to regenerate the sheets")
    for stage, path in zip(STAGES, paths):
        sheet = pg.Surface((4*CELL, 3*CELL), pg.SRCALPHA)
        for row, expression in enumerate(EXPRESSIONS):
            for col in range(4):
                sheet.blit(paint(stage, col, expression), (col*CELL, row*CELL))
        pg.image.save(sheet, str(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", required=True)
    parser.add_argument("--output", type=Path, default=ROOT)
    generate(parser.parse_args().output)
