# For placeable logics.

import pygame
import random
import time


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
        self.inspect_font = pygame.font.SysFont("consolas", 16)
        self.slot_font = pygame.font.Font(None, 16)
        self.inspecting = None #Basket's Open Window
        self.window_rect = None
        self.nearby_basket = None
        self.fish_chooser = None
        self.gear_menu = None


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

    def valid_spot(self, world_x, world_y, item_name = None):
        if not (
            0 < world_x < self.world.width
            and 0 <= world_y < self.world.height
        ):
            return False

        cell = (int(world_x // CELL), int(world_y // CELL))
        if cell in self.world.collission:
            return False

        if item_name == "Fish Net":
            return (
                self.world.is_water(world_x, world_y)
                and not self.world.blocked_by_object(world_x, world_y)
            )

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

        if not self.valid_spot(world_x, world_y, held.get("name")):
            self.notify("Can't Place that there.", error = True)
            return False

        placed = {
            **held,
            "x": world_x,
            "y": world_y
        }
        if self.data_for(held.get("name")).get("Interval"):
            placed["last_checked"] = time.time()
        self.placed_list().append(placed)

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

    def is_basket(self, name):
        #baskets have a rande but nets dont
        return "Range" in self.data_for(name)


    def find_open_basket(self, player_rect):
        for placed in self.placed_list():
            data = self.data_for(placed.get("name"))
            capacity = data.get("Capacity", 0)
            reach = data.get("Range", 0)

            if not self.is_basket(placed.get("name")) or capacity <= 0 or self.closest_point(placed, player_rect) > reach:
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

    #ISNPECTING

    def find_nearby_basket(self, player_rect):
        in_range = [
            placed for placed in self.placed_list()
            if self.data_for(placed.get("name"))
            and self.data_for(placed.get("name")).get("Capacity", 0) > 0
            and self.closest_point(placed, player_rect)
            <= self.data_for(placed.get("name")).get("Range", 0)
        ]
        return min(
            in_range,
            key = lambda placed: self.closest_point(placed, player_rect),
            default = None
        )

    def draw_inspect_prompt( self, screen, player_rect, y):
        basket = self.find_nearby_basket(player_rect)

        self.nearby_basket = basket

        if self.inspecting is not None:
            message = "Press E to Stop Inspecting."
        elif basket is not None:
            message = "Press E to Inspect Basket."
        else:
            return
        text = self.inspect_font.render(
            message,
            True,
            (255,255,255)
        )


        screen.blit(
            text,
            text.get_rect(
                midbottom = (screen.get_width() // 2, y)
            )
        )

    #BASKET WINDOW

    def open_inspect(self, player_rect):
        if self.inspecting is not None:
            self.inspecting = None
            return
        self.inspecting = self.find_nearby_basket(player_rect)

    def window_contains(self, pos):
        return (
            self.inspecting is not None
            and self.window_rect is not None
            and self.window_rect.collidepoint(pos)
        )


    def draw_inspect_window(self, screen, player_rect, camera_x, camera_y, zoom):
        basket = self.inspecting
        self.window_rect = None
        if basket is None:
            return

        data = self.data_for(basket.get("name"))
        if (
            basket not in self.placed_list()
            or self.closest_point(basket, player_rect) > data.get("Range",  0)

        ):
            self.inspecting = None
            return

        screen_x = round(
            (basket["x"] - camera_x) * zoom
        ) 
        screen_y = round(
            (basket["y"] - camera_y) * zoom
        ) 
        capacity = data.get("Capacity", 0)
        contents = basket.get("contents", [])
        size, gap, pad = 60, 6, 10

        window = pygame.Rect(
            0,0,
            min(capacity, 5) * (size + gap) - gap + pad * 2,
            ((capacity + 4) // 5) * (size + gap) - gap + 44
        )

        window.midbottom = (screen_x, screen_y - 50)
        window.clamp_ip(screen.get_rect())
        self.window_rect = window

        pygame.draw.rect(
            screen,
            (40,40,50),
            window,
            border_radius=8
        )

        pygame.draw.rect(
            screen,
            (255,255,255),
            window, 2,
            border_radius= 8
        )

        title = self.inspect_font.render(
            "Right Click to Pick up!",
            True,
            (255,255,255)
        )
        screen.blit(
            title,
            title.get_rect(
                midtop = (window.centerx, window.y + 8)
            )
        )

        columns = 5
        for index in range(capacity):
            column = index % columns
            row = index // columns
            slot = pygame.Rect(
                window.x + pad + column * (size + gap),
                window.y + 34 + row * (size + gap),
                size,
                size
            )
            pygame.draw.rect(
                screen,
                (70,70,85),
                slot,
                border_radius= 4
            )

            if index < len(contents):
                words = str(
                    contents[index].get("name", "?")
                ).split()[:3]
                for line, word in enumerate(words):
                    label = self.slot_font.render(
                        word,
                        True,
                        (255,255,255)
                    )
                    screen.blit(
                        label,
                        label.get_rect(
                            center = (
                                slot.centerx,
                                slot.y + 16 + line * 14
                            )
                        )
                    )


    #FISH NETS

    def update_nets(self):
        if self.fish_chooser is None:
            return

        now = time.time()
        for placed in self.placed_list():
            data = self.data_for(placed.get("name"))
            interval = data.get("Interval")
            if not interval:
                continue

            capacity = data.get("Capacity", 0)
            contents = placed.setdefault("contents", [])
            last = placed.setdefault("last_checked", now)

            #Full net (skips waiting line)

            if len(contents) >= capacity:
                placed["last_checked"] = now
                continue

            caught = 0
            while now - last >= interval and len(contents) < capacity:
                last += interval
                if random.uniform(0, 100) < data.get("Chance", 0):
                    contents.append(
                        self.fish_chooser(
                            luck_multi = 1.0,
                            mutation_bonus = 0
                        )
                    )
                    caught += 1

            #Keeps the leftover waiitng time
            if len(contents) >= capacity:
                last = now
            placed["last_checked"] = last

            if caught:
                self.player_data.save_inventory()
                self.notify(
                    f"{placed.get('name')} caught {caught} fish!"
                )


    #CONTENTS WINDOW
    
    def draw_contents_window(self, screen,window, title, capacity, contents):
        size, gap, pad = 60, 6, 10

        pygame.draw.rect(
            screen,
            (40,40,50),
            window,
            border_radius= 8
        )
        pygame.draw.rect(
            screen,
            (255,255,255),
            window,
            2,
            border_radius= 8
        )

        title_text = self.inspect_font.render(title, True, (255,255,255))
        screen.blit(
            title_text,
            title_text.get_rect(
                midtop = (
                    window.centerx,
                    window.y + 8
                )
            )
        )

        columns = 5
        for index in range(capacity):
            column = index % columns
            row = index // columns
            slot = pygame.Rect(
                window.x + pad + column * (size + gap),
                window.y + 34 + row * (size + gap),
                size,
                size
            )
            pygame.draw.rect(
                screen,
                (70,70,85),
                slot,
                border_radius= 4
            )

            if index < len(contents):
                words = str( contents[index].get("name", "?")).split()[:3]
                for line, word in enumerate(words):
                    label = self.slot_font.render(
                        word, 
                        True,
                        (255,255,255)
                    )
                    screen.blit(
                        label,
                        label.get_rect(
                            center = (
                                slot.centerx,
                                slot.y + 16 + line * 14
                            )
                        )
                    )

    def draw_net_hover(self, screen, camera_x, camera_y, zoom, mouse_pos):
        if self.inspecting is not None or self.gear_menu is not None:
            return

        world_x = mouse_pos[0] / zoom + camera_x
        world_y = mouse_pos[1] / zoom + camera_y
        placed = self.find_placed_item_at(world_x, world_y)
        if placed is None:
            return

        data = self.data_for(placed.get("name"))
        if not data.get("Interval"):
            return #only nets shwo this window upon hovered

        capacity = data.get("Capacity", 0)
        size, gap, pad = 60, 6, 10
        window = pygame.Rect(
            0, 0,
            min(capacity, 5) * (size + gap) - gap + pad * 2,
            ((capacity + 4) // 5) * (size + gap) - gap + 44
        )
        screen_x = round(
            (placed["x"] - camera_x) * zoom
        )
        screen_y = round(
            (placed["y"] - camera_y) * zoom
        )

        window.midbottom = (screen_x, screen_y - 50)
        window.clamp_ip(screen.get_rect())

        self.draw_contents_window(
            screen,
            window,
            "Right click to pick up!",
            capacity,
            placed.get("contents", [])
        )



    #DRAWING

    #GEAR MENU!!!

    def open_gear_menu(self, item, pos):
        self.gear_menu = {
            "item" : item,
            "pos" : pos
            }

    def gear_menu_rects(self, pos, item = None):
        x, y = pos
        rects = {"Unload" : pygame.Rect(x, y, 130, 30)}
        row = 1

        if item is None or self.is_basket(item.get("name")):
            rects["Place Down"] = pygame.Rect(x, y + 30 * row, 130, 30)
            row += 1

        rects["Lock/Unlock"] = pygame.Rect(x, y + 30 * row, 130, 30)
        return rects

    def draw_gear_menu(self, screen):
        if self.gear_menu is None:
            return

        for name, rect in self.gear_menu_rects(self.gear_menu["pos"], self.gear_menu["item"]).items():
            pygame.draw.rect(screen, (25, 62, 76), rect)
            pygame.draw.rect(screen, (61, 151, 225), rect, 2)
            label = self.label_font.render( name, True, (255,255,255))
            screen.blit(
                label,
                label.get_rect(
                    center = rect.center
                )
            )

    def handle_gear_menu_click(self, pos, player_rect):
        menu = self.gear_menu
        if menu is None:
            return
        self.gear_menu = None

        basket = menu["item"]
        rects = self.gear_menu_rects(menu["pos"], basket)

        if rects["Unload"].collidepoint(pos):
            self.unload(basket)

        elif "Place Down" in rects and rects["Place Down"].collidepoint(pos):
            self.place_from_inventory(basket, player_rect)

        elif rects["Lock/Unlock"].collidepoint(pos):
            basket["locked"] = not basket.get("locked", False)
            self.player_data.save_inventory()

    def unload(self, basket):
        contents = basket.setdefault("contents", [])
        moved = 0
        while contents:
            if self.player_data.add_to_inventory(contents[0]) is False:
                break
            contents.pop(0)
            moved += 1

        self.player_data.save_inventory()

        if moved:
            self.notify(f"Unloaded {moved} from the basket.")
        if contents:
            self.notify("Catches is full! Some fishes stayed in the basket...")

    def place_from_inventory(self, basket, player_rect):
        items = self.player_data.inventory["plr_inv"]
        index = next(
            (i for i, item in enumerate(items) if item is basket),
            None
            )
        if index is None:
            return

        center_x, center_y = player_rect.center
        if not self.valid_spot(center_x, center_y, basket.get("name")):
            self.notify("Can't place that there.", error = True)
            return

        item = items.pop(index)
        placed = {key: value for key, value in item.items() if key != "gear_slot"}
        placed.update(x=center_x, y=center_y)
        if self.data_for(item.get("name")).get("Interval"):
            placed["last_checked"] = time.time()

        self.placed_list().append(placed)
        self.player_data.save_inventory()
        self.notify(
            f"{item.get('name')} has been placed!"
        )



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

            #Full Basket Icon shows when full (obv)
            icon = None
            if placed.get("contents"):
                icon = get_item_icon(name + " Full", 2)
            if icon is None:
                icon = get_item_icon(name, 2)
            if icon is not None:
                surface.blit(
                    icon, icon.get_rect(center = pos)
                )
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
