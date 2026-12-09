"""Static, low-contrast depth and lighting for the winter side-view scenes."""

import math

import pygame

from .side_lighting import mix


def ridge_surface(surface, ridge, offset, layer, color, daylight):
    """Draw broad rock faces on a ridge using world-aligned sample points."""
    bottom = surface.get_height()
    step = 12
    start = math.floor((offset - 28) / step)
    stop = math.ceil((offset + surface.get_width() + 28) / step)
    points = [
        (round(index * step - offset), round(ridge(index * step - offset)))
        for index in range(start, stop + 1)
    ]
    pygame.draw.polygon(surface, color, [(points[0][0], bottom), *points, (points[-1][0], bottom)])
    shade = mix(color, (38, 63, 85), .11 + layer * .025)
    glint = mix(color, (189, 216, 219), (.22 + .12 * daylight) if not layer else .17)
    # Deliberately skip some faces so distant peaks are readable, not tiled.
    for i in range(len(points) - 4):
        world_index = i + start
        a, b, c, d, e = points[i:i + 5]
        if world_index % (5 if layer < 2 else 7) != 0:
            continue
        if min(a[1], b[1], c[1]) + 5 > max(a[1], b[1], c[1]):
            continue
        # The top edge follows the same ridge silhouette. The face stays inside it.
        tip = (d[0] - 4, max(b[1], c[1], d[1], e[1]) + 29 - layer * 4)
        pygame.draw.polygon(surface, shade, [b, c, d, tip])
        if layer < 2 and b[1] <= d[1]:
            pygame.draw.polygon(surface, glint, [a, b, c, (b[0] + 4, max(a[1], b[1], c[1]) + 5)])


def window_light(surface, project, column, night):
    """Project a tapered patch into the room, along the floor's depth axis."""
    beam = pygame.Surface(surface.get_size())
    cold = (8, 15, 23) if night else (30, 28, 18)
    for inset, strength in ((0, .48), (.10, .75), (.18, 1)):
        footprint = [
            (column + .20 + inset, .08 + inset),
            (column + .79 - inset, .08 + inset),
            (column + 1.24 - inset, 3.30 - inset * 3),
            (column + .19 + inset, 3.83 - inset * 3),
        ]
        pygame.draw.polygon(beam, tuple(round(c * strength) for c in cold),
                            [tuple(map(round, project(x, y))) for x, y in footprint])
    shadow = tuple(round(c * .4) for c in cold)
    pygame.draw.line(beam, shadow, project(column + .49, .28), project(column + .67, 3.43), 2)
    surface.blit(beam, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
