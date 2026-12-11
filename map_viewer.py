#For testing


import sys
from pathlib import Path

import pygame

from classes.world.world_map import WorldMap


ROOT = Path(__file__).resolve().parent

WIDTH = 1200
HEIGHT = 800
WATER_COLOR = (30, 144, 255)
CAM_SPEED = 400


fnc_path = sys.argv[1] if len(sys.argv) > 1 else ROOT / "projects" / "MyIsland.fnc"
island = sys.argv[2] if len(sys.argv) > 2 else None


pygame.init()

screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

world = WorldMap(fnc_path, island)
pygame.display.set_caption(f"Map Viewer (Test Tool)- {world.island}")

camera = pygame.Vector2(0,0)

running = True

while running:
    dt = clock.tick(60) / 1000

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    keys = pygame.key.get_pressed()
    camera.x += (keys[pygame.K_d] - keys[pygame.K_a]) * CAM_SPEED * dt
    camera.y += (keys[pygame.K_s] - keys[pygame.K_w]) * CAM_SPEED * dt
    camera.x = max(
        0,
        min(
            max(0, world.width - WIDTH),
            camera.x
        )
    )
    camera.y = max(
        0,
        min(
            max(0,world.height - HEIGHT),
            camera.y
        )
    )

    screen.fill(WATER_COLOR)
    world.draw(
        screen,
        round(camera.x),
        round(camera.y)
    )
    pygame.display.flip()

pygame.quit()

