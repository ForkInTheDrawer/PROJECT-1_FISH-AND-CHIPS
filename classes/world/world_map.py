# Testing Map creation if it actually works

import zipfile
import io
import json

import pygame

TILE = 16
SCALE = 2
CELL = TILE * SCALE

# Objects drawn Above the player

OVER_PLAYER_PREFIX = (
    "Tree_", "Chopped_Tree_", "Bush_", "Plant_", "Above_"
)

def is_over_player(name):
    return name.startswith(OVER_PLAYER_PREFIX)

class ZoneGroup:
    def __init__(self, rects):
        self.rects = rects

    def colliderect(self, other):
        return any(rect.colliderect(other) for rect in self.rects)


class WorldMap:
    def __init__(self, fnc_path, island = None):
        self.sheets = {}
        self.sprites = {}
        self._missing = set()
        self.tile_layers = []
        self.object_layers = []

        with zipfile.ZipFile(fnc_path) as bundle:
            manifest = json.loads(bundle.read("manifest.json"))
            if manifest.get("format") != "FNC":
                raise ValueError(f"{fnc_path} aint a FNC bundle cuh")

            self.island = island or self._start_island(manifest)
            map_data = json.loads(bundle.read(f"maps/{self.island}/map.json"))

            self.cols = map_data["cols"]
            self.rows = map_data["rows"]
            self.width = self.cols * CELL #World size in pixels
            self.height = self.rows * CELL

            self.collission = {tuple(cell) for cell in map_data.get("collission", [])}
            self.zones = [
                (
                    z["type"],
                    pygame.Rect(
                        z["x"] * CELL,
                        z["y"] * CELL,
                        z["w"] * CELL,
                        z["h"] * CELL
                    )
                )
                for z in map_data.get("zones", [])
            ]

            spawn = map_data.get("spawn")
            self.spawn = (spawn["x"], spawn["y"]) if spawn else None
            self.teleporter_links = {
                (link["x"], link["y"]) : (
                    link["destination_island"],
                    link["destination_x"],
                    link["destination_y"]
                )
                for link in map_data.get("teleporter_links", [])
            }

            for layer_data in map_data["layers"]:
                tiles = {}

                for tile in layer_data["tiles"]:
                    sheet = tile["sheet"]

                    if self._load_image(bundle, self.sheets, sheet, f"assets/tilesets/{sheet}"):
                        tiles[(tile["x"], tile["y"])] = (sheet, tile["tx"], tile["ty"])

                self.tile_layers.append(tiles)

                objects = []
                for obj in layer_data.get("objects", []):
                    name = obj["file"]

                    if self._load_image(bundle, self.sprites, name, f"assets/obj/{name}"):
                        objects.append((obj["x"], obj["y"], name))

                objects.sort(key=lambda o: (o[1], o[0]))
                self.object_layers.append(objects)

    @staticmethod

    def _start_island(manifest):
        parts = manifest.get("start_map", "").split("/")
        if len(parts) >= 3 and parts[0] == "maps":
            return parts[1]
        return "starting_island"

    def _load_image(self, bundle, store, key, path):
        if key in store:
            return True

        if path in self._missing:
            return False

        try:
            data = bundle.read(path)
        except KeyError: #Fallback
            print(f"Missing in bundle: {path}")
            self._missing.add(path)
            return False

        image = pygame.image.load(
            io.BytesIO(data),
            path
            ).convert_alpha()

        store[key] = pygame.transform.scale(
            image,
            (
                image.get_width() * SCALE,
                image.get_height() * SCALE
            )
        )
        return True


    def draw(self, screen, cam_x, cam_y):
        self.draw_tiles(screen, cam_x, cam_y)
        self.draw_objects(screen, cam_x, cam_y, over_player=False)
        self.draw_objects(screen, cam_x, cam_y, over_player=True)


    def draw_tiles(self, screen, cam_x, cam_y):
        view_x, view_y = screen.get_size()
        first_col = max(0, cam_x // CELL)
        last_col = min(self.cols -1 , (cam_x + view_x) // CELL)
        first_row = max(0, cam_y // CELL)
        last_row = min(self.rows - 1, (cam_y + view_y)// CELL)

        for tiles in self.tile_layers:
            for row in range(first_row, last_row + 1):
                for col in range(first_col, last_col + 1):
                    tile = tiles.get((col, row))
                    if tile is None:
                        continue
                    sheet, tx, ty = tile
                    screen.blit(
                        self.sheets[sheet],
                        (col * CELL - cam_x,
                        row * CELL - cam_y
                        ),
                        pygame.Rect(
                            tx * CELL,
                            ty * CELL,
                            CELL, CELL
                        )
                    )

    def draw_objects(self, screen, cam_x, cam_y, over_player = True):
        view_x, view_y = screen.get_size()

        for objects in self.object_layers:
            for col, row, name in objects:
                if is_over_player(name) != over_player:
                    continue
                sprite = self.sprites[name]


                
                x = col * CELL - cam_x
                y = (row + 1) * CELL - sprite.get_height() - cam_y
                if x + sprite.get_width() < 0 or x > view_x:
                    continue
                if y + sprite.get_height() < 0 or y > view_y:
                    continue
                screen.blit(sprite, (x, y))




    def is_walkable(self, rect):
        #rect is player hitbox
        if rect.left < 0 or rect.top < 0 or rect.right > self.width or rect.bottom > self.height:
            return False
        for col in range(rect.left // CELL, (rect.right - 1) // CELL + 1):
            for row in range(rect.top // CELL, (rect.bottom - 1) // CELL + 1):
                if (col,row) in self.collission:
                    return False
        return True

    def is_water(self, world_x, world_y):
        #No tile = WATER!!!!!
        col = int(world_x // CELL)
        row = int(world_y // CELL)
        has_water = False
        has_land = False

        for tiles in self.tile_layers:
            tile = tiles.get((col, row))
            if tile is None:
                continue
            if tile[0] == "Tileset_Water.png":
                has_water = True
            else:
                has_land = True
                
        return not has_land or has_water


    def is_near_water (self, rect, reach = 2):
        first_col = rect.left // CELL - reach
        last_col = (rect.right - 1) // CELL + reach
        first_row = rect.top // CELL - reach
        last_row = (rect.bottom - 1) // CELL + reach

        for col in range (first_col , last_col + 1):
            for row in range(first_row, last_row + 1):
                if self.is_water(col*CELL, row*CELL):
                    return True
        return False

    def blocked_by_object(self, world_x, world_y):
        for objects in self.object_layers:
            for col, row, name in objects:
                sprite = self.sprites[name]
                left = col * CELL
                top = (row + 1) * CELL - sprite.get_height()
                local_x = int(world_x - left)
                local_y = int(world_y - top)

                if (
                    0 <= local_x < sprite.get_width()
                    and 0 <= local_y < sprite.get_height()
                    and sprite.get_at((local_x, local_y)).a > 0
                ):
                    return True
        return False


    def zone_group(self, zone_type):
        return ZoneGroup(
            [rect for kind, rect in self.zones if kind == zone_type]
        )


    def spawn_pixel(self):
        if self.spawn is None:
            return None
        return (self.spawn[0] * CELL + CELL // 2, self.spawn[1] * CELL + CELL //2)

