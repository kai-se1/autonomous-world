"""Procedural pixel-art assets for the side-view landscape."""
from functools import lru_cache
import math
import random

import pygame

from .side_lighting import mix


def shade(color, amount):
    return tuple(max(0, min(255, channel + amount)) for channel in color)


@lru_cache(maxsize=384)
def earth_tile(rock, color, variant, size):
    rng = random.Random(variant)
    tile = pygame.Surface((16, 16))
    tile.fill(color)
    for _ in range(28):
        x, y = rng.randrange(16), rng.randrange(16)
        tile.fill(shade(color, rng.choice((-16, -8, 8, 15))), (x, y, rng.randint(1, 4), 1))
    for _ in range(3 if rock else 2):
        x, y = rng.randrange(12), rng.randrange(13)
        width = rng.randint(3, 7) if rock else 3
        points = [(x, y + 1), (x + width // 2, y - 1), (x + width, y + 1),
                  (x + width - 1, y + 3), (x + 1, y + 3)]
        pygame.draw.polygon(tile, shade(color, -20), points)
        pygame.draw.lines(tile, shade(color, 23), False, points[:3])
    return pygame.transform.scale(tile, (size, size))


def snow_bank(surface, x, y, width, rise, zoom, snow, ice, grass, seed):
    rng = random.Random(seed)
    for offset in range(width):
        top = round(y + offset * rise / width)
        wx = round(x) + offset
        crust = 2 + round(zoom * (1.7 + math.sin(offset * .45 + seed)))
        pygame.draw.line(surface, ice, (wx, top), (wx, top + crust))
        pygame.draw.line(surface, snow, (wx, top - 1), (wx, top + crust // 2))
        if offset % 3 == 0:
            depth = round(zoom * rng.randrange(4, 8))
            pygame.draw.line(surface, shade(grass, rng.randint(-13, 14)),
                             (wx, top + crust + 1), (wx, top + crust + depth))
    for _ in range(3):
        offset = rng.randrange(width)
        wx = round(x) + offset
        top = round(y + offset * rise / width)
        tip = top - round(zoom * rng.randint(2, 5))
        pygame.draw.lines(surface, shade(grass, 17), False,
                          [(wx - 2, tip + 1), (wx, top + 1), (wx + 1, tip)])


@lru_cache(maxsize=65)
def winter_feature(kind, snow, ice, ambient):
    """Draw one feature at native pixel size, with its foot at the bottom."""
    sizes = dict(pond=(56, 14), drift=(28, 12), boulder=(22, 19),
                 snag=(23, 36), reeds=(12, 15))
    art = pygame.Surface(sizes[kind], pygame.SRCALPHA)
    polygon = pygame.draw.polygon
    line = pygame.draw.line
    ellipse = pygame.draw.ellipse
    if kind == 'pond':
        ellipse(art, ice, (0, 2, 56, 12))
        ellipse(art, snow, (0, 0, 56, 12))
        ellipse(art, mix(ice, (103, 179, 212), .38), (4, 2, 48, 8))
        line(art, snow, (9, 5), (26, 4))
        pygame.draw.lines(art, shade(ice, -17), False, [(41, 3), (34, 6), (37, 8)])
        line(art, shade(ice, -17), (34, 6), (28, 7))
        line(art, shade(snow, -13), (41, 7), (46, 7))
    elif kind == 'drift':
        polygon(art, ice, [(0, 10), (6, 7), (11, 2), (17, 0), (23, 3), (27, 10), (20, 11)])
        polygon(art, snow, [(1, 9), (7, 6), (11, 2), (17, 0), (23, 3), (27, 8), (19, 6), (10, 8)])
        line(art, shade(snow, -18), (10, 5), (17, 3))
    elif kind == 'boulder':
        polygon(art, (72, 83, 94), [(0, 17), (3, 8), (9, 1), (16, 3), (21, 12), (20, 18), (5, 18)])
        polygon(art, (119, 132, 137), [(3, 8), (10, 6), (13, 12), (10, 17), (1, 16)])
        line(art, (92, 103, 111), (14, 13), (19, 14))
        art.fill(ambient, special_flags=pygame.BLEND_RGB_MULT)
        polygon(art, snow, [(2, 9), (5, 4), (9, 0), (16, 2), (20, 8), (14, 6), (10, 8)])
    elif kind == 'snag':
        polygon(art, (87, 65, 57), [(6, 35), (10, 29), (10, 8), (12, 2), (15, 0),
                                      (14, 28), (18, 34), (14, 35)])
        pygame.draw.lines(art, (97, 74, 60), False, [(12, 25), (5, 18), (1, 10)], 2)
        pygame.draw.lines(art, (97, 74, 60), False, [(13, 19), (20, 12), (21, 6)], 2)
        line(art, (154, 118, 89), (12, 10), (11, 30))
        art.fill(ambient, special_flags=pygame.BLEND_RGB_MULT)
        line(art, snow, (12, 2), (14, 0))
        line(art, snow, (16, 14), (20, 10))
        line(art, snow, (7, 34), (11, 32))
    elif kind == 'reeds':
        tips = ((1, 6), (4, 1), (8, 4), (11, 0))
        for x, y in tips:
            line(art, (143, 113, 76), (6, 13), (x, y))
            pygame.draw.rect(art, (108, 78, 61), (max(0, x - 1), y, 2, 4))
        art.fill(ambient, special_flags=pygame.BLEND_RGB_MULT)
        for x, y in tips:
            art.set_at((x, y), snow)
        line(art, ice, (3, 14), (9, 14))
    return art


@lru_cache(maxsize=64)
def tree(kind, wind):
    rng = random.Random(kind)
    surface = pygame.Surface((72, 96), pygame.SRCALPHA)
    lean = rng.randint(-5, 5)
    draw = pygame.draw
    draw.polygon(surface, (78, 58, 46), [(28, 94), (39, 94), (34 + lean, 24), (30 + lean, 26)])
    draw.line(surface, (146, 104, 65), (31, 91), (31 + lean, 41), 2)
    for y in range(55, 91, 5):
        x = round(32 + lean * (94 - y) / 70)
        draw.line(surface, (59, 51, 43), (x, y + 3), (x + rng.randrange(2, 6), y))
    if kind % 2:
        for level in range(5, -1, -1):
            y = 7 + level * 9 + rng.randrange(4)
            x = 33 + lean + rng.randint(-2, 2)
            for side in (-1, 1):
                reach = 7 + level * 4 + rng.randrange(5)
                edge = x + side * reach
                drop = rng.randrange(13, 20)
                draw.polygon(surface, (30, 65, 56),
                             [(x, y), (edge, y + drop), (edge - side * 5, y + drop - 1),
                              (edge + side, y + drop + 4), (x, y + 14)])
                draw.polygon(surface, (59, 105, 72) if side < 0 else (45, 87, 67),
                             [(x, y + 1), (edge - side * 2, y + drop - 1), (x, y + 10)])
                if rng.randrange(4):
                    draw.lines(surface, (139, 176, 176), False,
                               [(x + side * 3, y + 4), (edge - side * 7, y + drop - 5),
                                (edge - side * 2, y + drop)], 3)
                    draw.line(surface, (216, 228, 218), (x + side * 3, y + 3),
                              (edge - side * 7, y + drop - 6), 2)
    else:
        for target in ((17, 37), (47, 39), (33 + lean, 22)):
            draw.line(surface, (83, 63, 45), (34, 72), target, 3)
        for cx, cy in ((17, 48), (44, 48), (54, 37), (27, 35), (36, 22), (17, 30)):
            cx += rng.randint(-4, 4)
            cy += rng.randint(-4, 4)
            width, height = rng.randint(20, 30), rng.randint(19, 29)
            box = pygame.Rect(0, 0, width, height)
            box.center = cx, cy
            draw.ellipse(surface, (35, 64, 54), box)
            draw.ellipse(surface, (62, 107, 67), box.inflate(-3, -5).move(-1, -2))
            for _ in range(8):
                dx, dy = rng.randint(-7, 4), rng.randint(-7, 3)
                surface.fill(rng.choice(((92, 134, 75), (117, 149, 84), (75, 118, 66))),
                             (cx + dx, cy + dy, rng.randint(2, 5), 2))
    bent = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    for y in range(surface.get_height()):
        offset = round(wind * (max(0, 94 - y) / 94) ** 1.6)
        bent.blit(surface, (offset, y), (0, y, 72, 1))
    return bent


def tributary(surface, offset, light):
    """Draw the winding channel behind the nearest ridge."""
    for width, day, night in ((1.2, (86, 121, 123), (38, 61, 80)),
                              (.87, (127, 170, 173), (58, 88, 109))):
        banks = ([], [])
        for y in range(195, 381, 4):
            depth = (y - 195) / 185
            center = 528 - offset + (math.sin(y * .057) * 53 - 62) * depth
            half = (1 + 17 * depth ** 1.5) * width
            banks[0].append((center - half, y))
            banks[1].append((center + half, y))
        pygame.draw.polygon(surface, mix(night, day, light), banks[0] + banks[1][::-1])


def ravine_water(surface, project, deck, zoom, time, light):
    x, top = project(93.65, deck + .9)
    left, bottom = project(93, 25)
    right, _ = project(106, 25)
    if right < 0 or left >= surface.get_width() or bottom < 0 or top >= surface.get_height():
        return
    water = mix((40, 76, 103), (76, 139, 150), light)
    foam = mix((110, 150, 176), (211, 235, 225), light)
    pygame.draw.rect(surface, shade(water, -20), (left, bottom - 2 * zoom, right - left, 9 * zoom))
    pygame.draw.line(surface, foam, (left, bottom - 2 * zoom), (right, bottom - 2 * zoom))
    if bottom <= top:
        return
    pygame.draw.polygon(surface, water, [(x, top), (x + 11 * zoom, top),
                        (x + 13 * zoom, bottom), (x - 3 * zoom, bottom)])
    for i in range(5):
        dx = (2 * i + 1) * zoom
        pygame.draw.line(surface, shade(water, 24 - i * 7), (x + dx, top),
                         (x + dx - zoom, bottom), max(1, round(zoom)))
        for j in range(5):
            y = top + ((j + i * .31) / 5 * (bottom - top) + time * (44 + i * 9) * zoom) % (bottom - top)
            pygame.draw.line(surface, foam, (x + dx, y), (x + dx - zoom, min(bottom, y + (4 + i) * zoom)))
    for i in range(5):
        age = (time * 1.5 + i / 5) % 1
        pygame.draw.circle(surface, mix(foam, water, age),
                           (x + (i * 2 + age * 3) * zoom, top + age * 4 * zoom),
                           max(1, round((1.6 - age) * zoom)))
    for i in range(20):
        age = (time * (1 + i % 3 * .16) + i / 20) % 1
        dx = (i % 9 - 4) * (1 + age * 3)
        y = bottom - math.sin(age * math.pi) * (4 + i % 5) * zoom
        pygame.draw.circle(surface, mix(foam, water, age), (x + (5 + dx) * zoom, y),
                           max(1, round(zoom * (1.9 - age))))
    for i in range(12):
        px = left + ((i * 29 + time * (5 + i % 3)) * zoom) % (right - left)
        y = bottom + (i % 4 + 1) * zoom
        pygame.draw.line(surface, shade(water, 30), (px, y), (min(right, px + 6 * zoom), y))
