# For placeable logics.

import pygame
from math import hypot


from classes.ui_handling.icons import get_item_icon
from classes.world.world_map import CELL


class PlaceableManager:
    def __init__(self, player_data, world, dock, toolbar, notifications,item_data):
        self.player_data = player_data
        self.world = world
        self.dock = dock
        self.toolbar = toolbar
        self.notifications = notifications
        self.item_data = item_data
        
        self.label_font = pygame.font.Font(None, 18)


    #Other func

    def placed_list(self):
        return self.player_data.inventory.setdefault("placed_item", [])

    def data_for(self, name):
        return self.item_data.get("PLACEABLES", {}).get(name, {})

    def notify(self, message, error = False):
        if error:
            self.notifications.add_notif(
                message = message,
                border_color = (255, 70, 70),
                shake = True
            )
        else:
            self.notifications.add_notif(
                message = message,
                border_color = (70, 200, 120)
            )

    def distance_sensor(self, x, y, player_rect):
        return hypot(x - player_rect.centerx, y - player_rect.centery)

    def closest_point(self, placed, player_rect):
        near_x = max(player_rect.left, min (placed["x"], player_rect.right))
        near_y = max(player_rect.top, min(placed["y"], player_rect.bottom))
        return hypot(placed["x"] - near_x, placed["y"] - near_y)

    def valid_spot(self, world_x, world_y):
        if not (
            0 < world_x < self.world.width
            and 0 <= world_y < self.world.height
        ):
            return False

        cell = (int(world_x // CELL), int(world_y // CELL))
        if cell in self.world.collission:
            return False

        if any(
            rect.collidepoint(world_x, world_y)
            for rect in self.dock.rects
        ):
            return True

        return not (
            self.world.is_water(world_x, world_y)
            or self.world.blocked_by_object(world_x, world_y)
        )


    #PLACEMENT + PICKUP SYSTEM

    def place_held(self, world_x, world_y, player_rect, reach):
        slots = self.player_data.inventory["toolbar_slots"]
        held = slots[self.toolbar.selected_slot]
        #conditions
        if held is None:
            return False

        if self.distance_sensor(world_x, world_y, player_rect) > reach:
            self.notify("Too far to place!", error = True)
            return False

        if not self.valid_spot(world_x, world_y):
            self.notify("Can't Place that there.", error = True)
            return False

        self.placed_list().append(
            {
            **held, 
            "x" : world_x,
            "y" : world_y
            }
        )
        slots[self.toolbar.selected_slot] = None
        self.player_data.save_inventory()
        self.notify(f"{held.get('name')} has been placed!")
        return True

    def find_placed_item_at(self, world_x, world_y):
        #Reversed so its drawn at the top
        for placed in reversed(self.placed_list()):
            icon = get_item_icon(
                str(placed.get("name", "")), 2
            )
            area = icon.get_rect() if icon is not None else pygame.Rect(0,0, 40, 40)
            area.center = (placed["x"], placed["y"])
            if area.collidepoint(world_x, world_y):
                return placed
        return None

    def remove(self, placed):
        self.placed_list().remove(placed)
        self.player_data.save_inventory()

    #BASKETS

    def find_open_basket(self, player_rect):
        for placed in self.placed_list():
            data = self.data_for(placed.get("name"))
            capacity = data.get("Capacity", 0)
            reach = data.get("Range", 0)

            if capacity <= 0 or self.closest_point(placed, player_rect) > reach:
                continue
            if len(placed.get("contents", [])) < capacity:
                return placed
        return None
    

    def add_catch_to_basket(self, catch, basket):
        if basket is None or basket not in self.placed_list():
            return False

        capacity = self.data_for(basket.get("name")).get("Capacity", 0)
        contents = basket.setdefault("contents", [])
        if len(contents) >= capacity:
            return False

        contents.append(catch)
        self.player_data.save_inventory()
        self.notify(
            f"{catch.get('name', 'Catch')} went into the basket "
            f"({len(contents)}/{capacity})"
        )
        return True

    #DRAWING

    def draw_placed_item(self, surface, camera_x, camera_y):
        for placed in self.placed_list():
            name = str(placed.get("name", ""))
            pos = (
                round(
                    placed["x"] - camera_x ,
                ) ,
                round(
                    placed["y"] - camera_y
                )
            )

            reach = self.data_for(name).get("Range")
            if reach:
                pygame.draw.circle(surface, (255,255,255), pos, reach, 2)

            icon = get_item_icon(name, 2)
            if icon is not None:
                surface.blit(icon, icon.get_rect(center = pos))
            else:
                label = self.label_font.render(
                    name,
                    True,
                    (255,255,255)
                )
                box = pygame.Rect(
                    0,0,
                    max(40, label.get_width() + 8), 
                    40
                )
                box.center = pos
                pygame.draw.rect(
                    surface,
                    (204, 193, 182),
                    box
                )
                pygame.draw.rect(
                    surface,
                    (0,0,0),
                    box,
                    2
                )
                surface.blit(
                    label,
                    label.get_rect(
                        center = box.center
                    )
                )
