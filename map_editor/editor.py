import pygame
import json
import os

TILE = 16
SCALE = 2
CELL = TILE * SCALE

MAP_COLS = 80
MAP_ROWS = 60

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
PANEL_X = 980 #(Gap after map area)
PANEL_Y = 0

selected_tile = None
LAYER_NAMES = ["Ground", "Core Buildings", "Cosmetics"] #Bottom to Top btw
layers = [{}, {}, {}]
active_layer = 0
undo_stack = []
redo_stack = []
current_stroke = None

font = pygame.font.SysFont(None, 28)

#PANNING SYSTEM
cam_x = 0
cam_y = 0
PAN_SPEED = 8
VIEW_W = 960  #Width of map area.

palette_scroll = 0 # For Asset Panel.


def draw_grid():
    for col in range(MAP_COLS + 1):
        x = col * CELL - cam_x
        pygame.draw.line(
            screen,
            GRID_COLOR,
            (x, -cam_y),
            (x, MAP_ROWS * CELL - cam_y)
        )
        
    for row in range(MAP_ROWS + 1):
        y = row * CELL - cam_y
        pygame.draw.line(
            screen,
            GRID_COLOR,
            (-cam_x, y),
            (MAP_COLS * CELL - cam_x, y)
        )


SAVE_PATH = "maps/starting_island/map.json"
SHEET_FILE = "Tileset_Ground.png"   # the sheet the palette currently shows


def save_map():
    data = {
        "tile_size": TILE,
        "cols": MAP_COLS,
        "rows": MAP_ROWS,
        "layers": [],
    }
    for name, layer in zip(LAYER_NAMES, layers):
        tiles = [
            {"x": cx, "y": cy, "sheet": SHEET_FILE, "tx": tx, "ty": ty}
            for (cx, cy), (tx, ty) in layer.items()
        ]
        data["layers"].append({"name": name, "tiles": tiles})

    os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
    with open(SAVE_PATH, "w") as f:
        json.dump(data, f)
    print("Saved", sum(len(l) for l in layers), "tiles to", SAVE_PATH)


running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                active_layer = 0
            elif event.key == pygame.K_2:
                active_layer = 1
            elif event.key == pygame.K_3:
                active_layer = 2

            elif event.key == pygame.K_z and event.mod * pygame.KMOD_CTRL:
                if current_stroke is None and undo_stack:
                    stroke = undo_stack.pop()
                    for (layer_i, cell), (old, new) in stroke.items():
                        if old is None:
                            layers[layer_i].pop(cell, None)
                        else:
                            layers[layer_i][cell] = old
                    redo_stack.append(stroke)

            elif event.key == pygame.K_y and event.mod & pygame.KMOD_CTRL:
                if current_stroke is None and redo_stack:
                    stroke = redo_stack.pop()
                    for (layer_i, cell), (old, new) in stroke.items():
                        if new is None:
                            layers[layer_i].pop(cell, None)
                        else:
                            layers[layer_i][cell] = new
                    undo_stack.append(stroke)

            elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                save_map()
 
        if event.type == pygame.MOUSEWHEEL:
            if pygame.mouse.get_pos()[0] < VIEW_W:
                PAN_SPEED = max(2, min(40, PAN_SPEED + event.y *2))
                print(f"Pan Speed: {PAN_SPEED}")
            else:
                max_scroll = max(0, sheet_scaled.get_height() - screen.get_height())
                palette_scroll = max(0, min(max_scroll, palette_scroll - event.y * CELL))

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos

            sheet_rect = sheet_scaled.get_rect(topleft=(PANEL_X, PANEL_Y - palette_scroll))
            if sheet_rect.collidepoint(mx, my):
                col = (mx - PANEL_X) // CELL
                row = (my - PANEL_Y + palette_scroll) // CELL
                selected_tile = (col, row)
                print("Selected Tile:", selected_tile)


    #Camera panning System:
    keys = pygame.key.get_pressed()
    if keys[pygame.K_a]:
        cam_x -= PAN_SPEED
    if keys[pygame.K_d]:
        cam_x += PAN_SPEED
    if keys[pygame.K_w]:
        cam_y -= PAN_SPEED
    if keys[pygame.K_s]:
        cam_y += PAN_SPEED

    #Keep camera inside the map.

    max_cam_x = max(0, MAP_COLS * CELL - VIEW_W)
    max_cam_y = max (0, MAP_ROWS *CELL - screen.get_height())
    cam_x = max(0, min(max_cam_x , cam_x))
    cam_y = max(0, min(max_cam_y, cam_y))

    # Painting System
    mouse_buttons = pygame.mouse.get_pressed()
    mouse_x, mouse_y = pygame.mouse.get_pos()
    if mouse_x < VIEW_W:   # ignore the palette side
        hover_col = (mouse_x + cam_x) // CELL
        hover_row = (mouse_y + cam_y) // CELL
        if 0 <= hover_col < MAP_COLS and 0 <= hover_row < MAP_ROWS:
            
            editing = False
            new_val = None
            if mouse_buttons[0] and selected_tile is not None:
                editing = True
                new_val = selected_tile
            elif mouse_buttons[2]:
                editing = True

            if editing:
                cell = (hover_col, hover_row)
                old_val = layers[active_layer].get(cell)
                if old_val != new_val: 
                    if current_stroke is None:
                        current_stroke = {}
                    key = (active_layer, cell)
                    if key in current_stroke:
                        old_val = current_stroke[key][0] 
                    current_stroke[key] = (old_val, new_val)
                    if new_val is None:
                        layers[active_layer].pop(cell, None)
                    else:
                        layers[active_layer][cell] = new_val
                    

    if current_stroke is not None and not (mouse_buttons[0] or mouse_buttons[2]):
        undo_stack.append(current_stroke)
        redo_stack.clear()
        current_stroke = None
    
    screen.fill(BG_COLOR)
    screen.set_clip(
        pygame.Rect(
            0,0,
            VIEW_W,
            screen.get_height()
        )
    ) #(MAP ONLY DRAWS ON LEFT)

    for layer in layers:
        for (cell_col, cell_row), (tile_col, tile_row) in layer.items():
            source = pygame.Rect(
                tile_col * CELL,
                tile_row * CELL,
                CELL,
                CELL
            )
            screen.blit(
                sheet_scaled, 
                (cell_col * CELL - cam_x, cell_row * CELL - cam_y), 
                source
                )
    
    draw_grid()
    screen.set_clip(None)
    screen.blit(sheet_scaled, (PANEL_X, PANEL_Y - palette_scroll))
    if selected_tile is not None:
        box = pygame.Rect(
            PANEL_X + selected_tile[0] * CELL,
            PANEL_Y - palette_scroll + selected_tile[1] * CELL,
            CELL,
            CELL
        )
        pygame.draw.rect(
            screen,
            (255, 220, 0),
            box,
            2
        )



    label = f"Layer {active_layer + 1}: {LAYER_NAMES[active_layer]} (keys 1, 2, 3)"
    label_pos = (PANEL_X, screen.get_height() - 36)
    pygame.draw.rect(
        screen, 
        BG_COLOR, 
        (PANEL_X, screen.get_height() - 40, 400, 40)
        )

    screen.blit(
        font.render(
            label, True,
            (255,255,255)
        ),
        label_pos
    )
    pygame.display.flip()
    clock.tick(60)

pygame.quit()