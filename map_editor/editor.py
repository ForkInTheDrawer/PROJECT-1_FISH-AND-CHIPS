import pygame

TILE = 16
SCALE = 2
CELL = TILE * SCALE

MAP_COLS = 30
MAP_ROWS = 20

GRID_COLOR = (60,60,60)
BG_COLOR = (30,30,30)

pygame.init()
screen = pygame.display.set_mode((1400, 720))
pygame.display.set_caption("Fish n Chips - Dev Map Editor")
clock = pygame.time.Clock()

sheet = pygame.image.load("map_editor/assets/Tileset_Ground.png").convert_alpha()
test_tile = sheet.subsurface(pygame.Rect(0,0, TILE, TILE))

test_tile = pygame.transform.scale(test_tile, (CELL, CELL))
#Picker panel
sheet_scaled = pygame.transform.scale(
    sheet, (sheet.get_width() * SCALE, sheet.get_height() * SCALE)
)
PANEL_X = MAP_COLS * CELL + 20 #(Gap after map area)
PANEL_Y = 0

selected_tile = None


def draw_grid():
    for col in range(MAP_COLS + 1):
        x = col * CELL
        pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, MAP_ROWS * CELL))

    for row in range(MAP_ROWS +1):
        y = row * CELL
        pygame.draw.line(screen, GRID_COLOR, (0, y), (MAP_COLS * CELL, y))

running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos

            sheet_rect = sheet_scaled.get_rect(topleft = (PANEL_X, PANEL_Y))
            if sheet_rect.collidepoint(mx, my):
                col = (mx - PANEL_X) // CELL
                row = (my - PANEL_Y) // CELL
                print("Selected Tile:", selected_tile)

            
    screen.fill(BG_COLOR)
    screen.blit(test_tile,(CELL*2, CELL*2))
    draw_grid()
    screen.blit(sheet_scaled, (PANEL_X, PANEL_Y))
    if selected_tile is not None:
        box = pygame.Rect(
            PANEL_X + selected_tile[0] * CELL,
            PANEL_Y + selected_tile[1] * CELL,
            CELL,
            CELL
        )
        pygame.draw.rect(
            screen,
            (255, 220, 0),
            box,
            2
        )
    pygame.display.flip()
    clock.tick(60)

pygame.quit()