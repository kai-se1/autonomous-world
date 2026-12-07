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


def _ravine_palette(light):
    def color(day, night):
        return mix(night, day, light)

    deep = color((48, 99, 108), (24, 48, 73))
    water = color((79, 149, 158), (43, 84, 117))
    bright = color((152, 206, 204), (82, 136, 168))
    foam = color((224, 244, 233), (152, 190, 214))
    return deep, water, bright, foam


def _fall_x(lane, fraction):
    return 14 + 9 * fraction + 5 * fraction ** 3 + lane * (20 - 9 * fraction + 21 * fraction ** 4)


@lru_cache(maxsize=16)
def _ravine_sprite(drop, zoom, light):
    left = math.ceil(42 * zoom)
    top = math.ceil(24 * zoom)
    surface = pygame.Surface((left + math.ceil(208 * zoom) + 1,
                              top + math.ceil((drop + 34) * zoom) + 1))
    surface.set_colorkey((255, 0, 255), pygame.RLEACCEL)
    surface.fill((255, 0, 255))

    def point(x, y):
        return round(left + x * zoom), round(top + y * zoom)

    def polygon(color, points):
        pygame.draw.polygon(surface, color, [point(x, y) for x, y in points])

    def line(color, points, width=1):
        pygame.draw.lines(surface, color, False, [point(x, y) for x, y in points],
                          max(1, round(width * zoom)))

    deep, water, bright, foam = _ravine_palette(light)
    rock = mix((36, 48, 65), (79, 91, 96), light)
    ice = mix((58, 100, 135), (119, 179, 189), light)
    snow = mix((126, 153, 184), (222, 235, 228), light)

    polygon(rock, [(0, 0), (25, 7), (27, drop / 4), (35, drop * .46),
                   (32, drop * .64), (45, drop - 9), (58, drop + 5),
                   (10, drop + 13), (0, drop + 9)])
    for height, reach in ((.18, 28), (.37, 35), (.63, 37), (.83, 45), (.96, 51)):
        y = drop * height
        polygon(shade(rock, -12), [(0, y - 6), (reach * .6, y - 3), (reach, y + 5),
                                  (reach * .37, y + 13), (0, y + 9)])
        line(shade(rock, 20), [(1, y - 7), (reach * .53, y - 3), (reach - 5, y + 3)])

    # The tributary emerges between snow-covered stones and widens at the lip.
    polygon(rock, [(-42, -9), (-31, -16), (-21, -12), (-10, -14), (4, -10),
                   (17, -10), (39, -1), (33, 10), (14, 12), (-3, 2), (-28, -3)])
    polygon(deep, [(-35, -9), (-20, -10), (-6, -6), (6, -8), (23, -6), (36, 0),
                   (32, 11), (13, 10), (8, 3), (-5, -1), (-20, -4)])
    polygon(water, [(-34, -8), (-20, -8), (-5, -4), (7, -6), (22, -4), (34, 1),
                    (29, 8), (15, 8), (10, 1), (-5, -2), (-20, -5)])
    line(bright, [(-29, -7), (-19, -7), (-4, -3), (8, -5), (20, -3), (28, 1)])
    line(snow, [(-40, -10), (-31, -16), (-21, -12), (-13, -13), (-7, -11)], 2)
    line(ice, [(-36, -5), (-26, -3), (-14, -2), (-7, 0)])

    # The plunge pool spreads sideways and drains around the toe of the far bank.
    polygon(deep, [(10, drop + 2), (30, drop - 5), (65, drop - 4),
                   (100, drop + 2), (148, drop + 2), (191, drop + 8),
                   (207, drop + 18), (207, drop + 34), (188, drop + 28),
                   (152, drop + 19), (95, drop + 17), (39, drop + 20), (14, drop + 13)])
    polygon(water, [(17, drop + 3), (37, drop - 2), (63, drop), (101, drop + 5),
                    (150, drop + 5), (188, drop + 10), (207, drop + 21),
                    (207, drop + 29), (183, drop + 21), (145, drop + 13),
                    (94, drop + 13), (50, drop + 17), (25, drop + 13)])
    polygon(rock, [(207, drop - 14), (199, drop - 8), (187, drop - 6),
                   (179, drop + 1), (193, drop + 7), (207, drop + 18)])
    line(snow, [(186, drop - 6), (197, drop - 9), (207, drop - 14)], 2)
    line(ice, [(83, drop + 16), (105, drop + 15), (146, drop + 17), (166, drop + 22)], 2)
    polygon(bright, [(24, drop + 1), (35, drop - 3), (51, drop - 3),
                     (58, drop + 2), (73, drop + 4), (61, drop + 7),
                     (48, drop + 6), (37, drop + 10), (21, drop + 6)])

    # An unbroken curtain underlies the moving filaments and tapers mid-fall.
    levels = (0, .22, .52, .78, 1)

    def ribbon(color, start, end):
        polygon(color, [(_fall_x(start, f), drop * f) for f in levels] +
                [(_fall_x(end, f), drop * f) for f in reversed(levels)])

    ribbon(deep, -.12, 1.12)
    ribbon(water, 0, 1)
    ribbon(bright, .12, .36)
    ribbon(shade(water, -12), .56, .69)
    ribbon(shade(water, 22), .78, .95)
    line(foam, [(15, 0), (23, -1), (34, 0)])

    # Overlapping ice on the shaded wall leaves the center in motion.
    for x, y, length in ((2, 2, 33), (8, 4, 46), (14, 7, 24),
                         (5, drop * .39, 25), (12, drop * .42, 32),
                         (198, drop - 10, 16)):
        polygon(ice, [(x - 4, y), (x + 5, y - 2), (x + 4, y + length * .35),
                      (x + 1, y + length), (x - 1, y + length * .55)])
        line(snow, [(x - 3, y), (x + 1, y - 1), (x + 1, y + length * .53)])

    return surface, left, top


@lru_cache(maxsize=2)
def _ravine_frame(drop, zoom, light, frame):
    sprite, left, top = _ravine_sprite(drop, zoom, light)
    surface = sprite.copy()
    surface.set_colorkey(sprite.get_colorkey(), pygame.RLEACCEL)
    time = frame / 30

    def point(x, y):
        return round(left + x * zoom), round(top + y * zoom)

    def line(color, points, width=1):
        pygame.draw.lines(surface, color, False, [point(x, y) for x, y in points],
                          max(1, round(width * zoom)))

    _, _, bright, foam = _ravine_palette(light)
    for i in range(28):
        lane = ((i * 17) % 29 + 1) / 30
        phase = (time * (.71 + i % 5 * .09) + i * .618) % 1
        start = phase * (.40 + .60 * phase)
        end = min(1, start + .025 + .08 * phase)
        line(foam if i % 4 == 0 else bright,
             [(_fall_x(lane, f), drop * f) for f in (start, end)], 1 + (i % 7 == 0))

    # Turbulence stretches downstream while ballistic spray rises above contact.
    for i in range(16):
        age = (time * (.48 + i % 3 * .12) + i * .618) % 1
        x = 35 + (i % 5 - 1) * 3 + age * (23 + i % 8 * 17)
        y = drop + (i % 6 - 1) * 1.9 + age * 3
        length = 3 + age * (5 + i % 4 * 3)
        line(foam if age < .24 else bright,
             [(x, y + 1), (x + length * .35, y), (x + length, y)])
    for i in range(22):
        age = (time * (1.1 + i % 5 * .19) + i * .618) % 1
        x = 39 + (i % 7 - 3) * 3 + (i % 11 - 4) * 8 * age
        y = drop - 4 * age * (1 - age) * (8 + i % 9 * 3) + age * 6
        radius = (2.5 if i % 6 == 0 else 1.25) * (1 - .55 * age)
        pygame.draw.circle(surface, foam if age < .6 else bright, point(x, y),
                           max(1, round(radius * zoom)))
    return surface, left, top


def ravine_water(surface, project, deck, floor, zoom, time, light):
    left, top = project(93, deck + .30)
    right, bottom = project(106, floor)
    if right <= 0 or left - 42 * zoom >= surface.get_width() or bottom + 36 * zoom < 0:
        return
    if top - 24 * zoom >= surface.get_height():
        return

    # Local x is measured from the west wall in art pixels. Vertical fractions
    # keep the cliff and the falling water attached to the deck and ravine floor.
    drop = (floor - deck - .30) * 16 - 7

    if drop <= 0:
        return
    # Match the normal 30 FPS loop and reuse the same frame on faster displays.
    sprite, offset_x, offset_y = _ravine_frame(drop, zoom, light, int(time * 30))
    surface.blit(sprite, (round(left) - offset_x, round(top) - offset_y))
