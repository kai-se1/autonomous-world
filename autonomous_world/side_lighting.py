"""Cached lighting and atmospheric layers for the side-view renderer."""
import math
import random
from functools import lru_cache

import pygame


def mix(start, end, fraction):
    return tuple(round(a + (b - a) * fraction) for a, b in zip(start, end))


@lru_cache(maxsize=25)
def sky_image(light):
    surface = pygame.Surface((640, 400))
    zenith = mix((15, 24, 52), (66, 144, 179), light / 24)
    horizon = mix((86, 101, 132), (251, 221, 170), light / 24)
    for y in range(400):
        pygame.draw.line(surface, mix(zenith, horizon, min(1, (y / 270) ** 1.25)),
                         (0, y), (639, y))
    if light < 10:
        stars = random.Random(23)
        for _ in range(65):
            x, y = stars.randrange(640), stars.randrange(42, 187)
            strength = (1 - light / 10) * stars.uniform(.34, .86)
            surface.set_at((x, y), mix(surface.get_at((x, y)), (220, 231, 248), strength))
    return surface


@lru_cache(maxsize=12)
def cloud_alpha(image, light):
    cloud = tinted_sprite(image, mix((99, 116, 162), (255, 245, 230), light / 12)).copy()
    cloud.set_alpha(155)
    return cloud


@lru_cache(maxsize=32)
def tinted_sprite(image, color):
    tinted = image.copy()
    tinted.fill(color, special_flags=pygame.BLEND_RGB_MULT)
    return tinted


@lru_cache(maxsize=64)
def light_pool(width, height, strength):
    surface = pygame.Surface((width, height))
    for step in range(48, 0, -1):
        fraction = step / 48
        area = pygame.Rect(0, 0, max(1, round(width * fraction)), max(1, round(height * fraction)))
        area.center = surface.get_rect().center
        falloff = (1 - fraction * fraction) ** 3 * strength
        pygame.draw.ellipse(surface, tuple(round(channel * falloff) for channel in (88, 49, 16)), area)
    return surface


def warm_light(surface, x, y, width, height, strength=1):
    pool = light_pool(round(width), round(height), strength)
    surface.blit(pool, pool.get_rect(center=(round(x), round(y))), special_flags=pygame.BLEND_RGB_ADD)


@lru_cache(maxsize=96)
def shadow_image(width, height):
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    for step in range(10, 0, -1):
        area = pygame.Rect(0, 0, max(1, width * step // 10), max(1, height * step // 10))
        area.center = surface.get_rect().center
        pygame.draw.ellipse(surface, (27, 27, 38, (11 - step) * 11), area)
    return surface


def shadow(surface, x, y, width, height):
    image = shadow_image(round(width), round(height))
    surface.blit(image, image.get_rect(center=(round(x), round(y))))


def winter_particles(surface, time, daylight):
    near_color = mix((116, 141, 170), (242, 246, 239), .45 + daylight * .55)
    far_color = mix((116, 141, 170), (242, 246, 239), daylight * .6)
    for i in range(58):
        near = i % 4 == 0
        x = round(i * 83 + time * (13 if near else 6) + 5 * math.sin(time * .7 + i)) % 640
        y = round(i * 67 + time * ((25 if near else 10) + i % 7)) % 400
        size = 1 if not near else 2 + (i % 3 == 0)
        surface.fill(near_color if near else far_color, (x, y, size, min(size, 2)))
        if size == 3:
            surface.fill(near_color, (x + 1, y + 2, 1, 1))
    if daylight < .2:
        for i in range(8):
            pulse = math.sin(time * 2.1 + i * 2.7) ** 4
            x = round(30 + i * 81 + math.sin(time * .41 + i) * 11)
            y = round(237 + i % 4 * 14 + math.sin(time * .67 + i) * 7)
            surface.fill(mix((64, 94, 81), (209, 192, 103), pulse), (x, y, 2, 1))


@lru_cache(maxsize=96)
def smoke_puff(size, opacity):
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (173, 169, 171, opacity // 2), surface.get_rect())
    pygame.draw.ellipse(surface, (227, 218, 206, opacity), surface.get_rect().inflate(-2, -2))
    return surface


def chimney_smoke(surface, x, y, zoom, time):
    for i in range(8):
        age = (time * .38 + i / 8) % 1
        px = x + (36 * age ** 1.35 + math.sin(age * 12 + i) * age * 4) * zoom
        py = y - 60 * age * zoom
        puff = smoke_puff(max(4, round((5 + age * 18) * zoom)), round(12 * (1 - age)) * 9)
        surface.blit(puff, puff.get_rect(center=(round(px), round(py))))
