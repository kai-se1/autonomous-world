"""Background plate for the roofless side-view room."""
from functools import lru_cache

import pygame

from .side_lighting import sky_image


@lru_cache(maxsize=2)
def room_backdrop(night):
    surface = sky_image(0 if night else 15).copy()
    haze = (27, 36, 61) if night else (89, 112, 119)
    # Let the sky show above the walls and fade it into a cool lower vignette.
    vignette = pygame.Surface((160, 100), pygame.SRCALPHA)
    for y in range(100):
        vertical = (y / 100) ** 1.5
        for x in range(160):
            edge = ((x - 80) / 80) ** 2
            alpha = round(255 * min(.94, vertical * .86 + edge * .43))
            vignette.set_at((x, y), (*haze, alpha))
    surface.blit(pygame.transform.smoothscale(vignette, surface.get_size()), (0, 0))
    return surface
