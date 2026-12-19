import pygame
import json
import os
import sys
import io
import zipfile

import shutil
import re
import tkinter as tk
from tkinter import simpledialog, messagebox


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from classes.ui_handling.button import Button
from classes.animations import easing
from classes.animations.animation import Animation
#---------------

TILE = 16
SCALE = 2
CELL = TILE * SCALE

MAP_COLS = 80
MAP_ROWS = 60

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#Demo Mode:
#Starts a blank map that never saves womp womp
DEMO = "--demo" in sys.argv
demo_bundle = None
if DEMO:
    demo_bundle = zipfile.ZipFile(
        os.path.join(getattr(sys, "_MEIPASS", ROOT_DIR), "projects", "MyIsland.fnc")
    )

def load_image(bundle_path):
    if DEMO:
        if demo_bundle is None:
            raise RuntimeError("Demo bundle could not be opened")
        data = demo_bundle.read(bundle_path)
        return pygame.image.load(
            io.BytesIO(data), bundle_path
        ).convert_alpha()
    return pygame.image.load(
        os.path.join(PROJ_DIR, *bundle_path.split("/"))
    ).convert_alpha()



def ask_existing_folder(name):
    choice = {"value" : "cancel"}
    root = tk.Tk()
    root.title("Open .fnc")
    root.resizable(False, False)

    def pick(value):
        choice["value"] = value
        root.destroy()

    tk.Label(
        root,
        text = f"The folder {name} exists brp >:( \n"
                "Overwrite replaces EVERYTHING in it along w/ the bundle's content",
                padx = 20,
                pady = 15
    ).pack()

    row = tk.Frame(root, pady = 10)
    row.pack()
    tk.Button(
        row,
        text = "Overwrite",
        width = 12,
        command = lambda:
        pick("overwrite")
    ).pack(
        side = "left", padx = 5
    )

    tk.Button(
        row,
        text = "Create Folder",
        width = 16,
        command = lambda : pick("new")
    ).pack(side = "left", padx = 5)

    tk.Button(
        row,
        text="Cancel",
        width=10,
        command=lambda:pick("cancel")
    ).pack(side="left", padx=5)

    root.protocol("WM_DELETE_WINDOW", lambda: pick("cancel"))
    root.mainloop()
    return choice["value"]


def ask_new_folder_name(default_name):
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    result = None

    while True:
        name = simpledialog.askstring(
            "New Project Folder",
            "Name on Folder",
            initialvalue= default_name,
            parent = root
        )

        if name is None:
            break
        name = name.strip()

        if not re.fullmatch(r"[A-Za-z0-9 _-]{1,50}", name):
            messagebox.showerror(
                "Invalid name",
                "Use 1-50 characters, spaces, - or _ only.",
            parent = root
            )
            default_name = name
            continue

        if os.path.isdir(os.path.join(ROOT_DIR, "projects", name)):
            messagebox.showerror(
                "Already exists",
                f"projects/{name} already exists. Pick another name.",
                parent=root,
            )
            default_name = name
            continue
        result = name
        break
    root.destroy()
    return result



def open_fnc(fnc_path):
    try:
        bundle = zipfile.ZipFile(fnc_path)
    except (zipfile.BadZipFile, FileNotFoundError):
        print("Not a valid .fnc file: ", fnc_path)
        return None

    with bundle:
        names = bundle.namelist()

        if "manifest.json" not in names:
            print("No manifest.json at the root of", fnc_path)
            return None
        try:
            manifest = json.loads(bundle.read("manifest.json"))
        except ValueError:
            print("manifest.json could not be read")
            return None

        if manifest.get("format") != "FNC":
            print("manifest.json is not an FNC manifest")
            return None

        name = os.path.splitext(os.path.basename(fnc_path))[0]
        target = os.path.join(ROOT_DIR, "projects", name)
        target_abs = os.path.abspath(target)

        for member in names:
            dest = os.path.abspath(os.path.join(target_abs, member))
            if dest != target_abs and not dest.startswith(target_abs + os.sep):
                print("Unsafe path inside the bundle: ", member)
                return None

        if os.path.isdir(target):
            choice = ask_existing_folder(name)
            if choice == "cancel":
                return None
            if choice == "overwrite":
                shutil.rmtree(target)
            else:
                n = 2
                while os.path.isdir(f"{target}_{n}"):
                    n+=1
                new_name = ask_new_folder_name(f"{name}_{n}")
                if new_name is None:
                    return None
                target = os.path.join(ROOT_DIR, "projects", new_name)

        bundle.extractall(target)
    print("Opened", fnc_path, " -->> ", target)
    return target

PROJ_DIR = os.path.join(ROOT_DIR, "projects", "MyIsland")
if len(sys.argv) > 1 and not DEMO:
    opened_dir = open_fnc(os.path.abspath(sys.argv[1]))
    if opened_dir is None:
        sys.exit()
    PROJ_DIR = opened_dir





def ensure_project_folder():
    if DEMO:
        return
    for folder in ("maps", "assets/tilesets", "assets/obj"):
        os.makedirs(os.path.join(PROJ_DIR, folder), exist_ok=True)

    manifest_path = os.path.join(PROJ_DIR, "manifest.json")
    if not os.path.isfile(manifest_path):
        manifest = {
            "format": "FNC",
            "version": 1,
            "kind": "project",
            "start_map": "maps/starting_island/map.json", #NOTE: CHANGE THIS TO CHANGE THE START MAP.
        }
        with open(manifest_path, "w") as f:
            json.dump(manifest,f, indent=2)

ensure_project_folder()


def fix_manifest():
    if DEMO:
        return
    manifest_path = os.path.join(PROJ_DIR, "manifest.json")
    try:
        with open(manifest_path) as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        return

    manifest.pop("type", None)
    manifest["kind"] = "project"
    manifest["version"] = 1
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent = 2)

fix_manifest()


def export_fnc():
    if DEMO:
        return
    outpath = f"{PROJ_DIR}.fnc"
    temp_path = f"{outpath}.tmp"

    with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as bundle:
        for folder, _dirs, files in os.walk(PROJ_DIR):
            for file_name in files:
                full_path = os.path.join(folder,file_name)
                arc_name = os.path.relpath(full_path, PROJ_DIR).replace(os.sep, "/")
                bundle.write(full_path, arc_name)
    os.replace(temp_path, outpath)
    print("Exported: ", outpath)

GRID_COLOR = (60,60,60)
BG_COLOR = (30,30,30)
WATER_COLOR = (40, 110, 160)

pygame.init()
screen = pygame.display.set_mode((1400, 720))
clock = pygame.time.Clock()

glow_anim = Animation(0.0, 1.0, 0.6, easing.ease_in_out)

#Tile Picker panel
TILESET_FILES = [
    "Tileset_Ground.png",
    "Tileset_Water.png",
    "Tileset_Road.png",
    "Tileset_RockSlope.png",
    "Tileset_RockSlope_Simple.png",
]
TAB_LABELS = {
            "Tileset_RockSlope.png": "Slopes",
            "Tileset_RockSlope_Simple.png" : "Simple Slopes"
            }

sheets_scaled = {}

for sheet_file in TILESET_FILES:
    raw = load_image(f"assets/tilesets/{sheet_file}")
    sheets_scaled[sheet_file] = pygame.transform.scale(
        raw,
        (raw.get_width() * SCALE, raw.get_height() * SCALE)
    )
active_sheet = 0

OBJ_DIR = os.path.join(PROJ_DIR, "assets", "obj")
OBJECT_TABS = ["Trees", "Houses", "Objects"]
PALETTE_TABS = TILESET_FILES + OBJECT_TABS
object_sprites = {}
object_rects = {}

selected_obj = None

object_files = []

if DEMO and demo_bundle is not None:
    object_files = sorted(
        name.split("/")[-1]
        for name in demo_bundle.namelist()
        if name.startswith("assets/obj/") and name.lower().endswith(".png")
    )
if os.path.isdir(OBJ_DIR):
    object_files = sorted(f for f in os.listdir(OBJ_DIR) if f.lower().endswith(".png"))
for f in object_files:
    raw = load_image(f"assets/obj/{f}")
    object_sprites[f] = pygame.transform.scale(
        raw, (raw.get_width() * SCALE, raw.get_height() * SCALE)
    )

PAD=8
def object_tab_for(filename): #Prefixes that automatically goes to this Tab
    if filename.startswith(("Tree_", "Chopped_Tree_", "Bush_", "Plant_")):
        return "Trees"
    if filename.startswith(("House_",)):
        return "Houses"
    return "Objects"

object_rects = {tab : {} for tab in OBJECT_TABS}
for tab in OBJECT_TABS:
    files = [f for f in object_files if object_tab_for(f) == tab]
    total_height = sum(object_sprites[f].get_height() + PAD for f in files) + PAD
    palette = pygame.Surface(
        (384,
        max(total_height, 1)),
        pygame.SRCALPHA
    )
    y = PAD
    for f in files:
        s = object_sprites[f]
        palette.blit( s, (PAD, y))
        object_rects[tab][f] = pygame.Rect(
            PAD,
            y,
            s.get_width(),
            s.get_height()
        )
        y += s.get_height() + PAD
    sheets_scaled[tab] = palette
    
# FOR ZONES!!!!!
zones = {}
teleporter_links = {}

teleporter_link_mode = False
selected_teleporter = None

ZONE_TYPES = ["dock", "shop", "vendor", "teleporter"]
ZONE_COLORS = {
    "dock" : (200, 140, 60),
    "shop" : (80, 200, 120),
    "vendor" : (240, 210, 70),
    "teleporter" : (170, 90, 230)
    }
zone_type_index = 0
zone_mode = False
zone_drag_start = None
zone_font = pygame.font.Font(None, 22)

#FOR COLISSION SYSTEM CUH

collission = {}
collission_mode = False


spawns = {}
spawn_mode = False



def clamp_cell(pos):
    col = max(0, min (MAP_COLS - 1, (pos[0] + cam_x) // CELL))
    row = max(0, min(MAP_ROWS - 1, (pos[1] + cam_y) // CELL))
    return (col, row)

def zone_at(cell):
    best = None
    for (x,y), (ztype, w, h) in zones.items():
        if x <= cell[0] < x + w and y <= cell[1] < y + h:
            if best is None or w * h < best[1]:
                best = ((x, y), w * h)
    return best[0] if best else None

def draw_zone_box(x, y, w, h, ztype, alpha):
    rect = pygame.Rect(
        x * CELL - cam_x,
        y * CELL - cam_y,
        w * CELL,
        h * CELL
    )
    color = ZONE_COLORS[ztype]
    fill = pygame.Surface(rect.size, pygame.SRCALPHA)
    fill.fill((*color, alpha))
    screen.blit(
        fill,
        rect.topleft
    )
    pygame.draw.rect(screen, color, rect, 2)

    screen.blit(
        zone_font.render(
            ztype,
            True,
            (255,255,255)
        ),
        (rect.x + 4,
        rect.y + 4)
    )

def draw_collission():
    tint = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
    tint.fill((255, 0, 0, 90))
    for (c, r) in collission:
        screen.blit(tint, (c * CELL - cam_x, r* CELL - cam_y))


def draw_spawns():
    for (c,r) in spawns:
        rect = pygame.Rect(
            c * CELL - cam_x,
            r* CELL - cam_y,
            CELL, CELL
        )
        pygame.draw.rect(screen, (255, 80, 200), rect, 3)
        screen.blit(
            zone_font.render(
                "spawn",
                True,
                (255,255,255)
            ), 
            (rect.x + 3, rect.y + 3)
        )

def draw_zones():
    for (x, y), (ztype, w, h) in zones.items():
        draw_zone_box(x, y, w, h, ztype, 90)

    if zone_mode and zone_drag_start is not None: #Preview while dragging
        end = clamp_cell(pygame.mouse.get_pos())
        x0 = min(zone_drag_start[0], end[0])
        y0 = min(zone_drag_start[1], end[1])
        w = abs(zone_drag_start[0] - end[0]) + 1
        h = abs(zone_drag_start[1] - end[1]) + 1
        draw_zone_box(
            x0, 
            y0, 
            w, 
            h,
            ZONE_TYPES[zone_type_index],
            60
            )






def get_store(store_index):
    if store_index == 6:
        return zones
    if store_index == 7:
        return collission
    if store_index == 8:
        return spawns
    return layers[store_index] if store_index < 3 else object_layers[store_index - 3]

def glow_pulse (dt):
    global glow_anim
    value = glow_anim.update(dt)

    if glow_anim.finished_status:
        glow_anim = Animation(
            glow_anim.end_val,
            glow_anim.start_val,
            0.6,
            easing.ease_in_out
        )
        
    return value


def object_at(store, world_x, world_y):
    for (c, r), obj_name in sorted(
        store.items(), key=lambda it: (it[0][1], it[0][0]), reverse=True
    ):
        sprite = object_sprites.get(obj_name)
        if sprite is None:
            continue

        rect = pygame.Rect(
            c * CELL,
            (r + 1) * CELL - sprite.get_height(),
            sprite.get_width(),
            sprite.get_height()
        )

        if rect.collidepoint(world_x, world_y):
            return (c, r), obj_name
    return None

def draw_obj_hover():
    if view_all:
        return

    mouse_x, mouse_y = pygame.mouse.get_pos()
    if mouse_x >= VIEW_W:
        return

    hit = object_at(
        object_layers[active_layer],
        mouse_x + cam_x,
        mouse_y + cam_y
    )

    if hit is None:
        return

    (c,r), obj_name = hit
    sprite = object_sprites[obj_name]
    rect = pygame.Rect(
        c * CELL - cam_x,
        (r + 1) * CELL - sprite.get_height() - cam_y,
        sprite.get_width(),
        sprite.get_height()
    )

    pulse = glow_pulse(clock.get_time() / 1000)
    glow = pygame.Surface(
        (rect.w + 16, rect.h + 16),
        pygame.SRCALPHA
        )
    for ring in range(4):
        alpha = int((50 + 90 * pulse) * (ring + 1) / 4)
        pygame.draw.rect(
            glow,
            (255, 230, 80, alpha),
            glow.get_rect().inflate(-ring * 4, -ring * 4),
            2
        )
    screen.blit(
        glow,
        (rect.x - 8, rect.y - 8)
    )
    pygame.draw.rect(
        screen,
        (255, 240, 120),
        rect,
        2
        )






def draw_objects(layer_index):
    items = sorted(
        object_layers[layer_index].items(), 
        key=lambda 
        it: (it[0][1], it[0][0])
        )
    for (c,r), name in items:
        sprite = object_sprites.get(name)
        if sprite is None:
            continue

        x = c * CELL - cam_x
        y=(r + 1) * CELL - sprite.get_height() - cam_y
        screen.blit(sprite, (x,y))




sheet_scaled = sheets_scaled[TILESET_FILES[active_sheet]]



PANEL_X = 980 #(Gap after map area)
PANEL_Y = 0

# Initializing stuff

selected_tile = None
LAYER_NAMES = ["Ground", "Core Buildings", "Cosmetics"] #Bottom to Top btw
layers = [{}, {}, {}]
object_layers = [{}, {}, {}]
active_layer = 0
undo_stack = []
redo_stack = []
current_stroke = None
fill_mode = False
view_all = False
show_all_layers = False
unsaved_changes = False
demo_notice_until = 0
BASE_TITLE = "Fish N' CHIPS: Dev Map Editor "



font = pygame.font.SysFont(None, 28)

#PANNING SYSTEM
cam_x = 0
cam_y = 0
PAN_SPEED = 8
VIEW_W = 960  #Width of map area.

palette_scroll = 0 # For Asset Panel.
palette_scroll_x = 0 #Horizontal Scroll

#FUNCTION MAKING
def set_changes(value):
    global unsaved_changes
    unsaved_changes = value
    status = "DEMO - nothing is saved" if DEMO else ("Unsaved Changes" if unsaved_changes else "Saved")
    pygame.display.set_caption(f"{BASE_TITLE} - {status}")
set_changes(False)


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

    # data saving in json/.fnc file
def save_map():
    if DEMO:
        return
    data = {
        "tile_size": TILE,
        "cols": MAP_COLS,
        "rows": MAP_ROWS,
        "layers": [],
    }
    for name, layer, obj_layer in zip(LAYER_NAMES, layers, object_layers):
        tiles = [
            {"x": cx, "y": cy, "sheet": sheet_name, "tx": tx, "ty": ty}
            for (cx, cy), (sheet_name, tx, ty) in layer.items()
        ]

        objects = [
            {"x" : cx, "y" : cy, "file"  :obj_name}
        for (cx, cy), obj_name in obj_layer.items()
        ]

        data["layers"].append({"name": name, "tiles": tiles, "objects" : objects})

    data["collission"] = [[x, y] for (x,y) in collission]
    data["teleporter_links"] = [
    {
        "x": x,
        "y": y,
        "destination_island": destination[0],
        "destination_x": destination[1],
        "destination_y": destination[2]
    }
    for (x, y), destination in teleporter_links.items()
]

    data["spawn"] = None
    for (sx, sy) in spawns:
        data["spawn"] = {"x" : sx, "y" : sy}
        
    data["zones"] = [
        {
            "x": x,
            "y" : y,
            "type" : ztype,
            "w" : w,
            "h": h
            }
        for (x,y), (ztype, w,h) in zones.items()
    ]
    
    path = os.path.join(MAPS_DIR, current_island, "map.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w") as f:
        json.dump(data, f)
    set_changes(False)
    print("Saved", sum(len(l) for l in layers), "tiles to", path)


def save_teleporter_link(source, destination):
    source_island, source_x, source_y = source
    destination_island, destination_x, destination_y = destination

    if source_island == current_island:
        teleporter_links[(source_x, source_y)] = (
            destination_island,
            destination_x,
            destination_y
        )
        save_map()
        return
    path = os.path.join(MAPS_DIR, source_island, "map.json")

    with open(path) as f:
        data = json.load(f)
    links = data.get("teleporter_links", [])

    new_link = {
        "x" : source_x,
        "y": source_y,
        "destination_island" : destination_island,
        "destination_x": destination_x,
        "destination_y" : destination_y
    }

    for link in links:
        if link["x"] == source_x and link["y"] == source_y:
            link.update(new_link)
            break
    else:
        links.append(new_link)
    data["teleporter_links"] = links

    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Saved teleporter Link: {source} -> {destination}")


def load_map():
    if DEMO:
        return
    path = os.path.join(MAPS_DIR, current_island, "map.json")
    if not os.path.isfile(path):
        print("No save file found at", path)
        return
    with open(path) as f:
        data = json.load(f)

    for layer in layers:
        layer.clear()

    for obj_layer in object_layers:
        obj_layer.clear()
    
    for layer_index, layer_data in enumerate(data["layers"]):

        if layer_index >= len(layers):
            break
        for tile in layer_data["tiles"]:
            if 0 <= tile["x"] < MAP_COLS and 0 <= tile["y"] < MAP_ROWS:
                if tile.get("sheet") in sheets_scaled:
                    layers[layer_index][(tile["x"], tile["y"])] = (tile["sheet"], tile["tx"], tile["ty"])
        for obj in layer_data.get("objects", []):
            if 0 <= obj["x"] < MAP_COLS and 0 <= obj["y"] < MAP_ROWS and obj ["file"] in object_sprites:
                object_layers[layer_index][(obj["x"], obj["y"])] = obj["file"]
                
    undo_stack.clear()
    redo_stack.clear()

    zones.clear()
    collission.clear()
    teleporter_links.clear()
    for cx, cy in data.get("collission", []):
        collission[(cx, cy)] = True
    for z in data.get("zones", []):
        zones[(z["x"], z["y"])] = (z["type"], z["w"], z["h"])
    for link in data.get("teleporter_links", []):
        teleporter_links[(link["x"], link["y"])] = (
            link["destination_island"],
            link["destination_x"],
            link["destination_y"]
        )
    spawns.clear()
    if data.get("spawn"):
        spawns[(data["spawn"]["x"], data["spawn"]["y"])] = True



MAPS_DIR = os.path.join(PROJ_DIR, "maps")
MAX_ISLANDS = 5

def start_island_from_manifest():
    try:
        with open(os.path.join(PROJ_DIR, "manifest.json")) as f:
            parts = json.load(f).get("start_map", "").split("/")
        if len(parts) >= 3 and parts[0] == "maps":
            return parts[1]
    except (OSError, ValueError):
        pass
    return "starting_island"


current_island = "demo_island" if DEMO else start_island_from_manifest()


island_buttons = []
pending_clear = None

def clear_island(name):
    if name == current_island:
        for layer in layers:
            layer.clear()
        for obj_layer in object_layers:
            obj_layer.clear()
        undo_stack.clear()
        redo_stack.clear()
        zones.clear()
        collission.clear()
        teleporter_links.clear()
        spawns.clear()
        save_map()
    else:
        path = os.path.join(MAPS_DIR, name, "map.json")
        data = {
            "tile_size" : TILE,
            "cols" : MAP_COLS,
            "rows" : MAP_ROWS,
            "layers" : [{"name" : n, "tiles" : []} for n in LAYER_NAMES]
        }
        with open(path, "w") as f:
            json.dump(data, f)
    print("Cleared", name)

# Import Mechanism
def confirmation_ui(title, message):
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    answer = messagebox.askyesno(title, message, parent = root)
    root.destroy()
    return answer

def swap_island(target):
    if DEMO:
        return False
    if not confirmation_ui(
        "Swap Island Contents",
        f"Swaps the Contents of {current_island} and {target}\n \n "
        f"Unsaved Edits in {current_island} will be lost"
    ):
        return False
    a_path = os.path.join(MAPS_DIR, current_island, "map.json")
    b_path = os.path.join(MAPS_DIR, target, "map.json")
    temp_path = a_path + ".swap"

    shutil.copyfile(a_path, temp_path)
    shutil.copyfile(b_path, a_path)
    os.replace(temp_path, b_path)

    load_map()
    print(f"Swapped {current_island} <-> {target}")
    return True
    



def export_island(target):
    if DEMO:
        return False
    if not confirmation_ui(
        "Copy island",
        f"Replace EVERYTHING in '{target}' with the contents of '{current_island}'?\n\n"
        f"'{current_island}' stays as it is. This can't be undone."
    ):
        return False

    source_path = os.path.join(MAPS_DIR, current_island, "map.json")
    target_path = os.path.join(MAPS_DIR, target, "map.json")
    shutil.copyfile(source_path, target_path)
    print(f"Copied {current_island} -> {target}")
    return True


def fill_region(start, new_val):
    if not (0 <= start[0] < MAP_COLS and 0 <= start[1] < MAP_ROWS):
        return
    layer = layers[active_layer]
    target = layer.get(start)
    if target == new_val:
        return

    stroke = {}
    stack = [start]
    seen = {start}

    while stack:
        cx, cy = stack.pop()
        stroke[(active_layer, (cx, cy))] = (target, new_val)

        if new_val is None:
            layer.pop((cx, cy), None)

        else:
            layer[(cx, cy)] = new_val

        for n in (
            (cx +1, cy), 
            (cx - 1, cy), 
            (cx, cy +1 ),
            (cx, cy -1)
            ):
            if (
                0 <= n [0] < MAP_COLS
                and 0 <= n[1] < MAP_ROWS
                and n not in seen
                and layer.get(n) == target
            ):
                seen.add(n)
                stack.append(n)

    undo_stack.append(stroke)
    redo_stack.clear()


def list_islands():
    if not os.path.isdir(MAPS_DIR):
        return []
    found = []
    for entry in sorted(os.listdir(MAPS_DIR)):
        if os.path.isfile(os.path.join(MAPS_DIR, entry, "map.json")):
            found.append(entry)
    return found

def rebuild_island_buttons():
    island_buttons.clear()
    if DEMO: 
        return
    x, y = PANEL_X, 460
    for name in list_islands():
        rect = pygame.Rect(x, y, 70, 36)
        btn = Button(
            name[:8], 
            (255, 255, 255), 
            rect, 
            (50, 50, 50), 
            (80, 80, 80)
            )
        btn.font = pygame.font.Font(None, 20)   # smaller text for the narrow buttons
        island_buttons.append((name, btn))
        x += 78

    if len(island_buttons) < MAX_ISLANDS:
        rect = pygame.Rect(x, y, 36, 36)
        plus = Button(
            "+", 
            (255, 255, 255), 
            rect, 
            (50, 90, 50), 
            (80, 130, 80)
            )
        plus.font = pygame.font.Font(None, 20)
        island_buttons.append((None, plus))

rebuild_island_buttons()

sheet_buttons = []
for tab_index, sheet_file in enumerate(PALETTE_TABS):
    rect = pygame.Rect(
        PANEL_X + (tab_index % 6) * 70,
        504 + (tab_index // 6) * 35,
        66,
        30
    )
    tab = Button (
        TAB_LABELS.get(sheet_file, sheet_file.replace("Tileset_", "")).replace(".png", ""),
        (255,255,255),
        rect,
        (50,50,50),
        (80,80,80)
    )
    tab.font = pygame.font.Font(None, 20)
    sheet_buttons.append((tab_index, tab))

load_map()

running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and not view_all:
                show_all_layers = not show_all_layers
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                show_all_layers = False
                view_all = False
            
            if event.key == pygame.K_1:
                active_layer = 0
            elif event.key == pygame.K_2:
                active_layer = 1
            elif event.key == pygame.K_3:
                active_layer = 2
            elif event.key == pygame.K_4:
                view_all = True

            # FOR ZONE & COLLISSION
            elif event.key == pygame.K_c:
                spawn_mode = False
                collission_mode = not collission_mode
                zone_mode = False
                zone_drag_start = None
            elif event.key == pygame.K_p:
                spawn_mode = not spawn_mode
                collission_mode = False
                zone_drag_start = None
            elif event.key == pygame.K_q:
                collission_mode = False
                spawn_mode = False
                zone_mode = not zone_mode
                zone_drag_start = None
            elif event.key == pygame.K_t: #Teleporter linking system
                teleporter_link_mode = not teleporter_link_mode

                if not teleporter_link_mode:
                    selected_teleporter = None

                zone_mode = False
                collission_mode = False
                spawn_mode = False
                zone_drag_start = None
                print("Teleporter Link Mode:", teleporter_link_mode)

            elif event.key == pygame.K_TAB: #Cycle between zone types
                zone_type_index = (zone_type_index + 1) % len(ZONE_TYPES)

            # UNDO AND REDO SYSTEM
            elif event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
                if current_stroke is None and undo_stack:
                    stroke = undo_stack.pop()
                    for (store_index, cell), (old, new) in stroke.items():
                        if old is None:
                            get_store(store_index).pop(cell, None)
                        else:
                            get_store(store_index)[cell] = old
                    redo_stack.append(stroke)
            elif event.key == pygame.K_y and event.mod & pygame.KMOD_CTRL:
                if current_stroke is None and redo_stack:
                    stroke = redo_stack.pop()
                    for (store_index, cell), (old, new) in stroke.items():
                        if new is None:
                            get_store(store_index).pop(cell, None)
                        else:
                            get_store(store_index)[cell] = new
                    undo_stack.append(stroke)

            #SAVING AND LOADING SYSTEM
            elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                if DEMO:
                    demo_notice_until = pygame.time.get_ticks() + 2500
                save_map()
                export_fnc()

            elif event.key == pygame.K_DELETE and event.mod & pygame.KMOD_CTRL:
                if not DEMO and current_stroke is None:
                    if confirmation_ui(
                        "Clear Island",
                        f"Clear EVERYTHING in '{current_island}'?"
                    ) and confirmation_ui(
                        "Are you REALLY sure?",
                        f"Seriously, this will delete EVERYTHING"
                    ):
                        clear_island(current_island)
                        cam_x = 0
                        cam_y = 0


            elif event.key == pygame.K_l and event.mod & pygame.KMOD_CTRL:
                if DEMO:
                    demo_notice_until = pygame.time.get_ticks() + 2500
                if current_stroke is None:
                    load_map()

            # FILL MODE
            elif event.key == pygame.K_f:
                fill_mode = not fill_mode
                print(f"Fill Mode {fill_mode}")


        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pending_clear = None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            for island_name, button in island_buttons:
                if island_name is not None and button.rect.collidepoint(event.pos):
                    if pending_clear == island_name:
                        clear_island(island_name)
                        pending_clear = None
                        if island_name == current_island:
                            cam_x = 0
                            cam_y = 0
                    else:
                        pending_clear = island_name
                        print("Right-click", island_name, "again to clear it.")
                    break


        for island_name, button in island_buttons:
            if button.is_clicked(event):
                if island_name is None:
                    save_map()
                    existing = list_islands()
                    n = 1
                    while f"island_{n}" in existing:
                        n+=1
                    current_island = f"island_{n}"
                    
                    for layer in layers:
                        layer.clear()
                    for obj_layer in object_layers:
                        obj_layer.clear()
                    undo_stack.clear()
                    
                    redo_stack.clear()
                    zones.clear()
                    collission.clear()
                    teleporter_links.clear()
                    spawns.clear()
                    save_map()
                    rebuild_island_buttons()
                    cam_x = 0
                    cam_y = 0
                    break


                elif (
                    island_name != current_island
                    and current_stroke is None
                    and pygame.key.get_mods() & pygame.KMOD_ALT
                ):
                    if swap_island(island_name):
                        cam_x = 0
                        cam_y = 0


                elif (
                    island_name != current_island
                    and current_stroke is None
                    and pygame.key.get_mods() & pygame.KMOD_SHIFT
                ):
                    export_island(island_name)


                elif island_name != current_island and current_stroke is None:
                    save_map()
                    current_island = island_name
                    load_map()
                    cam_x = 0
                    cam_y = 0


        for tab_index, tab in sheet_buttons:
            if tab.is_clicked(event):
                active_sheet = tab_index
                sheet_scaled = sheets_scaled[PALETTE_TABS[tab_index]]
                palette_scroll = 0
                palette_scroll_x = 0
                selected_obj = None
                selected_tile = None

        if (
            event.type == pygame.MOUSEBUTTONDOWN 
            and event.pos[0] < VIEW_W 
            and PALETTE_TABS[active_sheet] in OBJECT_TABS
            and current_stroke is None 
            and not view_all
            and not zone_mode
            and not collission_mode
            and not spawn_mode
            and not teleporter_link_mode
            ):
            w_x = event.pos[0] + cam_x
            w_y = event.pos[1] + cam_y
            obj_cell = (w_x//CELL, w_y//CELL)
            store = object_layers[active_layer]

            if event.button == 1 and selected_obj is not None:

                if 0 <= obj_cell[0] < MAP_COLS and 0 <= obj_cell[1] < MAP_ROWS:
                    old_obj = store.get(obj_cell)

                    if old_obj != selected_obj:
                        store[obj_cell] = selected_obj
                        undo_stack.append({(active_layer + 3, obj_cell): (old_obj, selected_obj)})
                        redo_stack.clear()
                        set_changes(True)

            elif event.button == 3:
                hit = object_at(store, w_x, w_y)

                if hit is not None:
                    del store[hit[0]]
                    undo_stack.append({(active_layer + 3, hit[0]): (hit[1], None)})
                    redo_stack.clear()

        if (event.type == pygame.MOUSEBUTTONDOWN 
            and fill_mode 
            and event.pos[0] < VIEW_W
            and not view_all
            and not zone_mode
            and not collission_mode
            and not spawn_mode
            and not teleporter_link_mode
            ):
            cell = (
                (event.pos[0] + cam_x) // CELL,
                (event.pos[1] + cam_y) // CELL
            )
            if event.button == 1 and selected_tile is not None:
                if PALETTE_TABS[active_sheet] not in OBJECT_TABS:
                    fill_region(cell, selected_tile)
            elif event.button == 3:
                if PALETTE_TABS[active_sheet] not in OBJECT_TABS:
                    fill_region(cell, None)

        #Spawnpoint placing System
        if (
            spawn_mode and not view_all
            and event.type == pygame.MOUSEBUTTONDOWN
            and event.pos[0] < VIEW_W
            and event.button in (1,3)
        ):
            spawn_cell = clamp_cell(event.pos)
            spawn_stroke = {}
            if event.button == 1 and spawn_cell not in spawns:
                for old_cell in list(spawns):
                    spawn_stroke[(8, old_cell)] = (True, None)
                    del spawns[old_cell]
                spawns[spawn_cell] = True
                spawn_stroke[(8, spawn_cell)] = (None, True)
            elif event.button == 3 and spawn_cell in spawns:
                del spawns[spawn_cell]
                spawn_stroke[(8, spawn_cell)] = (True, None)
            if spawn_stroke:
                undo_stack.append(spawn_stroke)
                redo_stack.clear()
                set_changes(True)

        # Teleporter selection
        if (
            teleporter_link_mode
            and not view_all
            and event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and event.pos[0] < VIEW_W
        ):
            clicked_cell = clamp_cell(event.pos)
            zone_key = zone_at(clicked_cell)

            if zone_key is not None and zones[zone_key][0] == "teleporter":
                clicked_teleporter = (
                    current_island,
                    zone_key[0],
                    zone_key[1]
                )
                if selected_teleporter is None:
                    selected_teleporter = clicked_teleporter
                    print(f"Selected source: {selected_teleporter}")
                elif clicked_teleporter == selected_teleporter:
                    print(f"Choose a different teleporter as destination")
                else:
                    save_teleporter_link(
                        selected_teleporter,
                        clicked_teleporter
                    )
                    print(f"Linked: {selected_teleporter} -> {clicked_teleporter}")
                    selected_teleporter = None
            else:
                print("Click on a Teleporter Zone")


        #Zone Drag placing & deletion system
        if (
            zone_mode
            and not view_all
            and event.type == pygame.MOUSEBUTTONDOWN
            and event.pos[0] < VIEW_W
        ):
            zone_cell = clamp_cell(event.pos)
            if event.button == 1:
                zone_drag_start = zone_cell
            elif event.button == 3:
                zone_key = zone_at(zone_cell)
                if zone_key is not None:
                    old_zone = zones.pop(zone_key)
                    undo_stack.append(
                        {(6, zone_key) : (old_zone, None)}
                    )
                    redo_stack.clear()
                    set_changes(True)

        if (
            zone_mode
            and event.type == pygame.MOUSEBUTTONUP
            and event.button == 1
            and zone_drag_start is not None
        ):
            end_cell = clamp_cell(event.pos)
            x0 = min(zone_drag_start[0], end_cell[0])
            y0 = min(zone_drag_start[1], end_cell[1])
            w = abs(zone_drag_start[0] - end_cell[0]) + 1
            h = abs(zone_drag_start[1] - end_cell[1]) + 1
            new_zone = (ZONE_TYPES[zone_type_index], w, h)
            old_zone = zones.get((x0, y0))
            zones[(x0, y0)] = new_zone
            undo_stack.append(
                {(6, (x0, y0)) : (old_zone, new_zone)},)
            redo_stack.clear()
            set_changes(True)
            zone_drag_start = None


        # PANNING SPEED
        if event.type == pygame.MOUSEWHEEL:
            if pygame.mouse.get_pos()[0] < VIEW_W:
                PAN_SPEED = max(2, min(40, PAN_SPEED + event.y *2))
                print(f"Pan Speed: {PAN_SPEED}")
            else:
                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                    max_scroll_x = max(0, sheet_scaled.get_width()-420)
                    palette_scroll_x = max(0, min(max_scroll_x, palette_scroll_x - event.y * CELL))
                elif event.x !=0:
                    max_scroll_x = max(0,sheet_scaled.get_width()-420)
                    palette_scroll_x = max(0,  min(max_scroll_x, palette_scroll_x + event.x * CELL))
                else:
                    max_scroll = max(0,sheet_scaled.get_height()-screen.get_height())    
                    palette_scroll = max(0, min(max_scroll, palette_scroll -event.y * CELL))                


        #Item/road placing system
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            sheet_rect = sheet_scaled.get_rect(topleft=(PANEL_X, PANEL_Y - palette_scroll))
            if sheet_rect.collidepoint(mx, my) and PALETTE_TABS[active_sheet] not in OBJECT_TABS:
                col = (mx - PANEL_X + palette_scroll_x ) // CELL
                row = (my - PANEL_Y + palette_scroll) // CELL
                selected_tile = (TILESET_FILES[active_sheet], col, row)
                selected_obj = None
                print("Selected Tile:", selected_tile)

            if sheet_rect.collidepoint(mx,my) and PALETTE_TABS[active_sheet] in OBJECT_TABS:
                local = (mx - PANEL_X, my - PANEL_Y + palette_scroll)
                for obj_name, rect in object_rects[PALETTE_TABS[active_sheet]].items():
                        if rect.collidepoint(local):
                            selected_obj = obj_name
                            selected_tile = None
                            print("Selected obj: ", obj_name)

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

    if (
        mouse_x < VIEW_W 
        and not fill_mode 
        and not view_all
        and not zone_mode
        and not collission_mode
        and not spawn_mode
        and not teleporter_link_mode
        and PALETTE_TABS[active_sheet] not in OBJECT_TABS
        ):   # ignore the palette side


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
                    set_changes(True)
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
                    


    # Collision painting
    if collission_mode and mouse_x < VIEW_W and not view_all:
        hover_cell = (
            (mouse_x + cam_x) // CELL,
            (mouse_y + cam_y) // CELL
        )
        if 0 <= hover_cell[0] < MAP_COLS and 0 <= hover_cell[1] < MAP_ROWS:
            new_val = None
            painting = False
            if mouse_buttons[0]:          # left: block
                new_val = True
                painting = True
            elif mouse_buttons[2]:        # right: clear
                painting = True

            if painting:
                old_val = collission.get(hover_cell)
                if old_val != new_val:
                    set_changes(True)
                    if current_stroke is None:
                        current_stroke = {}
                    key = (7, hover_cell)
                    if key in current_stroke:
                        old_val = current_stroke[key][0]
                    current_stroke[key] = (old_val, new_val)
                    if new_val is None:
                        collission.pop(hover_cell, None)
                    else:
                        collission[hover_cell] = new_val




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
    
    screen.fill(
        WATER_COLOR,
        pygame.Rect(
            -cam_x,
            -cam_y,
            MAP_COLS * CELL,
            MAP_ROWS * CELL
        )
    )

    visible_layers = range(len(layers)) if (view_all or show_all_layers) else [active_layer]
    for layer_index in visible_layers:
        layer = layers[layer_index]
        for (cell_col, cell_row), (sheet_name, tile_col, tile_row) in layer.items():
            
            source = pygame.Rect(
                tile_col * CELL,
                tile_row * CELL,
                CELL,
                CELL
            )
            screen.blit(
                sheets_scaled[sheet_name], 
                (cell_col * CELL - cam_x, cell_row * CELL - cam_y), 
                source
                )
        draw_objects(layer_index)

    #EVERYTHING GETTING DRAWN
    draw_grid()
    if not zone_mode:
        draw_obj_hover()
    if zone_mode or view_all or teleporter_link_mode:
        draw_zones()
    if spawn_mode or view_all:
        draw_spawns()
    if collission_mode or view_all:
        draw_collission()
    screen.set_clip(None)
    screen.blit(
        sheet_scaled,
        (PANEL_X, PANEL_Y),
        pygame.Rect(
            palette_scroll_x,
            palette_scroll,
            420,
            screen.get_height()
        )
    )


    if selected_tile is not None and selected_tile[0] == PALETTE_TABS[active_sheet]:
        box = pygame.Rect(
            PANEL_X + selected_tile[1] * CELL - palette_scroll_x,
            PANEL_Y - palette_scroll + selected_tile[2] * CELL,
            CELL,
            CELL
        )
        pygame.draw.rect(
            screen,
            (255, 220, 0),
            box,
            2
        )


    for island_name, button in island_buttons:
        button.draw(screen)
        if island_name is not None and island_name == pending_clear:
            pygame.draw.rect(screen, (220,60,60), button.rect, 3)

        if island_name == current_island:
            pygame.draw.rect(
                screen,
                (255, 220,0),
                button.rect,
                2
            )

    if selected_obj is not None and PALETTE_TABS[active_sheet] in OBJECT_TABS:
        r = object_rects[PALETTE_TABS[active_sheet]][selected_obj]
        pygame.draw.rect(
            screen, (255, 220, 0),
            pygame.Rect(PANEL_X + r.x - 2, PANEL_Y  - palette_scroll + r.y - 2, r.w+4, r.h+4),
            2,
        )
    for tab_index, tab in sheet_buttons:
        tab.draw(screen)
        if tab_index == active_sheet:
            pygame.draw.rect(screen, (255, 220, 0), tab.rect, 2)
    
    
    #Labels n stuff
    if view_all:
        label = "View All (Read only)"
    else:
        label = f"Layer {active_layer + 1}: {LAYER_NAMES[active_layer]} (keys 1-4)"
    if show_all_layers:
        label += " [showing all layers.]"
    if fill_mode:
        label += "  [FILL]"
    if zone_mode:
        label = f"ZONE: {ZONE_TYPES[zone_type_index]} (Tab = ZType, Q = Exit)"
    if spawn_mode:
        label = "SPAWN: left = place, right = remove (P = exit)"
    if collission_mode:
        label = "COLLISSION: left = block, right = clear (C - exit)"
    if teleporter_link_mode:
        label = "TELEPORTER LINK: click a teleporter (T = exit)"
        if selected_teleporter is not None:
            label += f" | Selected: {selected_teleporter[0]}"

    if DEMO and pygame.time.get_ticks() < demo_notice_until:
        label = "DEMO: saving & Loading Disabled."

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