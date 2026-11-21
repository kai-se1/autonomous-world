"""Stage-1 evidence: terrain and ten original residents before the UI rewrite."""
import os
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
from autonomous_world.model import World
from autonomous_world.viewstate import Camera, Observer
from autonomous_world.world_renderer import WorldRenderer
from autonomous_world.pixelart import person


def main():
    pygame.init()
    pygame.display.set_mode((1360,900))
    screen = pygame.display.get_surface()
    screen.fill((246,235,205))
    font = pygame.font.SysFont('yugothic,meiryo,msgothic',18)
    w = World()
    viewport = pygame.Rect(0,60,960,840)
    camera = Camera(w.size,viewport.width,viewport.height)
    WorldRenderer(w).draw(screen,w,camera,Observer(w),viewport,0,1,0)
    screen.blit(font.render('Autonomous World / 初期ビジュアル',True,(83,67,48)),(20,16))
    screen.blit(font.render('オリジナル住民 10人',True,(83,67,48)),(985,80))
    for i in range(10):
        x,y = 1000+(i%3)*110,125+(i//3)*175
        sprite = pygame.transform.scale(person(i,'idle','down',0,'normal'),(64,96))
        screen.blit(sprite,(x,y))
        screen.blit(font.render(f'ID {i}',True,(83,67,48)),(x+10,y+105))
    Path('screenshots').mkdir(exist_ok=True)
    pygame.image.save(screen,'screenshots/01-initial-terrain-residents.png')
    pygame.quit()


if __name__ == '__main__':
    main()
