"""Draw the original Haru winter trial at the game's native skin resolution."""
from pathlib import Path
import pygame as pg

INK = (44, 36, 43)
HAIR = (105, 64, 49)
LIGHT_HAIR = (170, 111, 66)
FACE = (243, 194, 151)
SHADE = (204, 143, 117)
COAT = (62, 111, 95)
LIGHT_COAT = (108, 156, 120)
OLIVE = (44, 77, 70)
SCARF = (235, 163, 78)
SOCK = (72, 75, 89)
BOOT = (85, 59, 53)

def draw_pose(direction, frame, moving):
    if direction == "left":
        return pg.transform.flip(draw_pose("right", frame, moving), True, False)
    s = pg.Surface((32, 48), pg.SRCALPHA)
    side = direction == "right"
    back = direction == "up"
    step = (3, 0, -3, 0)[frame] if moving else 0
    bob = (-1 if frame % 2 else 0) if moving else (0, -1, -1, 0)[frame]

    def polygon(color, points):
        pg.draw.polygon(s, color, points)

    def rect(color, x, y, w, h):
        pg.draw.rect(s, color, (x, y, w, h))

    def limb(x, dx, lift):
        polygon(INK, [(x, 34), (x+5, 34), (x+dx+5, 45-lift), (x+dx-1, 45-lift)])
        polygon(SOCK, [(x+1, 35), (x+4, 35), (x+dx+4, 44-lift), (x+dx, 44-lift)])
        rect(INK, x+dx-1, 43-lift, 8, 5)
        rect(BOOT, x+dx, 44-lift, 6, 3)
        rect((133, 93, 69), x+dx+1, 44-lift, 4, 1)

    limb(17 if not side else 14, -step, int(moving and frame in (1, 2)))
    limb(10 if not side else 15, step, int(moving and frame in (0, 3)))
    polygon(INK, [(10, 23+bob), (22, 23+bob), (26, 35+bob), (22, 39+bob), (9, 39+bob), (6, 35+bob)])
    polygon(COAT, [(11, 24+bob), (21, 24+bob), (24, 34+bob), (22, 37+bob), (10, 37+bob), (8, 35+bob)])
    rect(LIGHT_COAT, 11, 27+bob, 3, 7)
    rect(OLIVE, 10, 36+bob, 12, 2)
    if not back:
        rect(OLIVE, 17, 27+bob, 1, 8)
        for y in (30, 34):
            rect(SCARF, 17, y+bob, 1, 1)
    swing = (0, -2, 0, 2)[frame] if moving else 0
    armx = 12 if side else 22
    rect(INK, armx, 27+bob+swing, 5, 9)
    rect(OLIVE, armx+1, 28+bob+swing, 3, 5)
    rect(SHADE, armx+1, 33+bob+swing, 3, 2)
    rect(SCARF, 10, 23+bob, 13, 4)
    rect((249, 196, 105), 12, 23+bob, 8, 1)
    rect((182, 102, 59), 19 if not back else 9, 26+bob, 3, 5)

    polygon(INK, [(7, 11+bob), (8, 7+bob), (11, 5+bob), (12, 2+bob),
                  (16, 4+bob), (20, 3+bob), (24, 7+bob), (26, 11+bob),
                  (26, 19+bob), (22, 24+bob), (12, 24+bob), (7, 20+bob)])
    polygon(HAIR, [(8, 12+bob), (9, 8+bob), (13, 4+bob), (16, 6+bob),
                   (20, 5+bob), (24, 8+bob), (25, 12+bob), (25, 19+bob),
                   (21, 23+bob), (12, 23+bob), (8, 19+bob)])
    polygon(LIGHT_HAIR, [(10, 9+bob), (14, 6+bob), (19, 7+bob), (16, 9+bob), (12, 11+bob)])
    if not back:
        if side:
            polygon(SHADE, [(12, 16+bob), (18, 15+bob), (22, 11+bob), (25, 14+bob),
                            (25, 17+bob), (27, 18+bob), (25, 20+bob), (22, 23+bob), (15, 22+bob)])
            rect(FACE, 18, 16+bob, 7, 4)
            rect(FACE, 20, 14+bob, 4, 2)
            eyes = (22,)
        else:
            polygon(SHADE, [(9, 16+bob), (12, 12+bob), (15, 14+bob), (19, 11+bob),
                            (24, 14+bob), (24, 19+bob), (21, 23+bob), (12, 22+bob), (9, 19+bob)])
            polygon(FACE, [(10, 16+bob), (13, 14+bob), (16, 15+bob), (20, 12+bob),
                           (23, 15+bob), (23, 19+bob), (20, 21+bob), (12, 21+bob), (10, 19+bob)])
            eyes = (13, 20)
        for x in eyes:
            rect(INK, x, 17+bob, 2, 1 if not moving and frame == 3 else 2)
        rect((150, 81, 70), 24 if side else 17, 21+bob, 1, 1)
    else:
        rect((76, 53, 48), 9, 19+bob, 13, 2)
        rect(LIGHT_HAIR, 12, 10+bob, 2, 5)
    return s

def main(output):
    output.mkdir(exist_ok=True)
    for pose in ("idle", "move"):
        sheet = pg.Surface((128, 192), pg.SRCALPHA)
        for row, direction in enumerate(("down", "left", "right", "up")):
            for frame in range(4):
                sheet.blit(draw_pose(direction, frame, pose == "move"), (32*frame, 48*row))
        target = output / f"0-{pose}.png"
        if target.exists():
            raise FileExistsError(target)
        pg.image.save(sheet, str(target))

if __name__ == "__main__":
    import sys
    main(Path(sys.argv[1]))
