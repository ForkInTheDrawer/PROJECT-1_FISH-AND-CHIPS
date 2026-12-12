#NOTE: Test stuff here.


import sys
from pathlib import Path

import pygame
from classes.world.world_map import WorldMap, CELL

ROOT = Path(__file__).resolve().parent

WIDTH, HEIGHT = 1200, 800
WATER_COLOR = (30, 144, 255)
SPEED = 200   # the game base walkspeed

ZONE_COLORS = {
    "dock": (200, 140, 60),
    "shop": (80, 200, 120),
    "vendor": (240, 210, 70),
    "teleporter": (170, 90, 230),
}
fnc_path = sys.argv[1] if len(sys.argv) > 1 else ROOT / "projects" / "MyIsland.fnc"
island = sys.argv[2] if len(sys.argv) > 2 else None

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
world = WorldMap(fnc_path, island)

player = pygame.Rect(0, 0, 30, 50)   # same size as the player hitbox
spawn = world.spawn_pixel()
player.center = spawn if spawn else (world.width // 2, world.height // 2)
pos = pygame.Vector2(player.topleft)

running = True

while running:
    dt = clock.tick(60) / 1000

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False
    keys = pygame.key.get_pressed()
    direction = pygame.Vector2(
        keys[pygame.K_d] - keys[pygame.K_a],
        keys[pygame.K_s] - keys[pygame.K_w],
    )
    if direction.length_squared() > 0:
        direction.normalize_ip()

    old_x = pos.x
    pos.x += direction.x * SPEED * dt
    if not world.is_walkable(pygame.Rect(round(pos.x), round(pos.y), player.width, player.height)):
        pos.x = old_x

    old_y = pos.y
    pos.y += direction.y * SPEED * dt
    if not world.is_walkable(pygame.Rect(round(pos.x), round(pos.y), player.width, player.height)):
        pos.y = old_y

    world_rect = pygame.Rect(round(pos.x), round(pos.y), player.width, player.height)
    cam_x = round(pos.x + player.width / 2 - WIDTH / 2)
    cam_y = round(pos.y + player.height / 2 - HEIGHT / 2)

    screen.fill(WATER_COLOR)
    world.draw(screen, cam_x, cam_y)

    for kind, rect in world.zones:
        pygame.draw.rect(
            screen, 
            ZONE_COLORS.get(
                kind, (255, 255, 255)
                ), 
                rect.move(-cam_x, -cam_y),
                2)
    tint = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
    tint.fill((255, 0, 0, 70))
    for col, row in world.collission:                     # blocked cells
        screen.blit(tint, (col * CELL - cam_x, row * CELL - cam_y))

    pygame.draw.rect(screen, (255, 0, 0), world_rect.move(-cam_x, -cam_y))

    inside = [kind for kind, rect in world.zones if rect.colliderect(world_rect)]
    pygame.display.set_caption(f"Walk test - {world.island} - standing in: {inside}")
    pygame.display.flip()

pygame.quit()

