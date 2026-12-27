# Gear system from inventory system (done to make gear system clearer + easier to maintain)

import pygame
import json

from classes.ui_handling.icons import get_item_icon
from utility_manager import resource_path

#placeable settigns: (Capacity, Range, ETC) from the json fiel

with resource_path("data/gear_items.json").open(encoding="utf-8") as file:
    PLACEABLE_DATA = json.load(file).get("PLACEABLES", {})


class GearWindow:
    def draw(self, screen, window_rect, 
             inventory, border_color, 
             info_font, text_color, 
             dragging_inventory_index = None,
             selected_indexes = None,
             toolbar_slots = None,
             toolbar_slot_rects = None
             ):

        panel_rect = pygame.Rect(
            window_rect.x + 25,
            window_rect.y + 120,
            240,
            350
        )

        pygame.draw.rect(
            screen,
            (25,62,76),
            panel_rect,
            border_radius=10
        )

        pygame.draw.rect(
            screen,
            border_color,
            panel_rect,
            2,
            border_radius=10
        )

        panel_title = info_font.render(
            "EQUIPMENT",
            True,
            text_color
        )

        screen.blit(
            panel_title,
            (panel_rect.x + 12, panel_rect.y + 12)
        )

        #char placeholder

        char_rect = pygame.Rect(
            panel_rect.x + 135,
            panel_rect.y + 130,
            80,
            80
        )

        pygame.draw.rect(
            screen,
            (210, 55,55),
            char_rect,
            border_radius = 5
        )

        #equipment slots
        slot_width = 68
        slot_height = 56
        slot_gap = 6

        slot_start_y = panel_rect.centery - (
            (5 * slot_height + 4 * slot_gap) // 2
        )
        equipment_slots = ["Head", "Body", "Ring", "Boots", "Backpack"]
        #Loop for slots
        for index, slot_name in enumerate(equipment_slots):
            slot_rect = pygame.Rect(
                panel_rect.x + 20,
                slot_start_y + index * (
                    slot_height + slot_gap
                ),
                slot_width,
                slot_height
            )

            pygame.draw.rect(
                screen,
                (16,43,58),
                slot_rect,
                2,
                border_radius= 7
            )


            slot_text = pygame.font.Font(None, 22).render(
                slot_name,
                True,
                text_color
            )

            screen.blit(
                slot_text,
                slot_text.get_rect(
                    center = (
                        slot_rect.centerx,
                        slot_rect.centery - 7
                    )
                )
            )
            equipped_item = inventory["equipped_gear"].get(slot_name)

            if equipped_item is None:
                slot_display = "Empty"
            else:
                slot_display = str(equipped_item.get("name", "Unknown"))
            slot_font = pygame.font.Font(None, 17)
            while slot_display and slot_font.size(slot_display)[0] > slot_width - 8:
                slot_display = slot_display[:-1]

            if equipped_item is not None and slot_display != equipped_item.get("name"):
                slot_display = slot_display[:-3] + "..."
            slot_text = slot_font.render(
                slot_display,
                True,
                (170, 190, 190)
            )
            
            screen.blit(
                slot_text,
                slot_text.get_rect(center = (
                    slot_rect.centerx,
                    slot_rect.centery + 13
                ))
            )



        # grid + filter
        items_by_slot = self.get_visible_items_by_slot(inventory)



        slot_width = 76
        slot_height = 76
        slot_gap = 8
        columns = 5
        rows = 4

        grid_x = window_rect.x + 300
        grid_y = window_rect.y + 90
        hovered_index = self.get_slot_index_at_pos(
            pygame.mouse.get_pos(),
            window_rect
        )
        mouse_pos = pygame.mouse.get_pos()
        hovered_toolbar_index = None

        if toolbar_slot_rects:
            for index, slot_rect in enumerate(toolbar_slot_rects):
                if slot_rect.collidepoint(mouse_pos):
                    hovered_toolbar_index = index
                    break
        #Grid
        for slot_index in range(columns * rows):

            column = slot_index % columns
            row = slot_index // columns

            slot_rect = pygame.Rect(
                grid_x + column * (slot_width + slot_gap),
                grid_y + row * (slot_height + slot_gap),
                slot_width,
                slot_height
            )

            pygame.draw.rect(
                screen,
                (25,62,76),
                slot_rect,
                border_radius= 5
            )
            if slot_index == hovered_index or (
                selected_indexes is not None
                and slot_index in items_by_slot
                and items_by_slot[slot_index][0] in selected_indexes
            ):
                pygame.draw.rect(
                    screen,
                    (255, 210, 90),
                    slot_rect,
                    4,
                    border_radius= 5
                )
            else:
                pygame.draw.rect(
                    screen,
                    border_color,
                    slot_rect,
                    2,
                    border_radius= 5
                )
            #Grid drawing (again)
            if (
                slot_index in items_by_slot
                and items_by_slot[slot_index][0] != dragging_inventory_index
                ):
                _, item = items_by_slot[slot_index]

                item_name = str(item.get("name", "Unknown"))
                item_category = str(item.get("category", "Unknown"))
                name_font = pygame.font.Font(None, 19)

                detail_font = pygame.font.Font(None, 17)

                def fit_text(text, font, max_width):
                    text = str(text)

                    while text and font.size(text + "...")[0] > max_width:
                        text = text[:-1]
                    if text != str(item_name) and font.size(text + "...")[0] <= max_width:
                        text += "..."
                    return font.render(text, True, text_color)
                name_text = fit_text(item_name, name_font, slot_width - 10)
                category_text = fit_text(item_category, detail_font, slot_width - 10)


                item_icon = get_item_icon(item_name, 2)

                if item_icon is not None:
                    screen.blit(
                        item_icon,
                        item_icon.get_rect(center = slot_rect.center)
                    )
                else:
                    screen.blit(
                        name_text,
                        name_text.get_rect(
                            center = (
                                slot_rect.centerx,
                                slot_rect.y + 25
                            )
                        )
                    )

                    screen.blit(
                        category_text,
                        category_text.get_rect(
                            center = (
                                slot_rect.centerx,
                                slot_rect.y + 50
                            )
                        )
                    )

                quantity = int(item.get("quantity", 1))
                if quantity > 1:
                    quantity_text = detail_font.render(
                        f"x {quantity}", True,
                        (255, 210, 90)
                    )
                    screen.blit(
                        quantity_text,
                        quantity_text.get_rect(
                            topright = (slot_rect.right - 5,
                                        slot_rect.y + 4)
                        )
                    )

                if item.get("locked", False):
                    lock_text = pygame.font.Font(None, 19).render(
                        "LOCKED",
                        True,
                        (255,190, 70)
                    )
                    screen.blit(
                        lock_text,
                        lock_text.get_rect(
                            center = (
                                slot_rect.centerx,
                                slot_rect.bottom - 8
                            )
                        )
                    )

        # Gear item inspection

        selected_item = None

        if dragging_inventory_index is None:

            # First priority: item hovered in Gear grid
            if hovered_index is not None and hovered_index in items_by_slot:
                _, selected_item = items_by_slot[hovered_index]

            # Second priority: item hovered in toolbar slot 1
            elif (
                hovered_toolbar_index == 0
                and toolbar_slots is not None
                and len(toolbar_slots) > 0
            ):
                selected_item = toolbar_slots[0]

        if selected_item is not None:

            pygame.draw.rect(
                screen,
                (25, 62, 76),
                panel_rect,
                border_radius=10
            )

            pygame.draw.rect(
                screen,
                border_color,
                panel_rect,
                2,
                border_radius=10
            )

            panel_title = info_font.render(
                "GEAR DETAILS",
                True,
                text_color
            )

            screen.blit(
                panel_title,
                (panel_rect.x + 12, panel_rect.y + 15)
            )

            details_font = pygame.font.Font(None, 20)
            text_x = panel_rect.x + 12
            text_y = panel_rect.y + 55
            detail_icon = get_item_icon(str(selected_item.get("name", "")), 2)

            if detail_icon is not None:
                screen.blit(
                    detail_icon,
                    detail_icon.get_rect(
                        midtop = (panel_rect.centerx, panel_rect.y + 35)
                    )
                )
                text_y = panel_rect.y + 105

            max_width = panel_rect.width - 24
            line_height = 23

            details = [
                ("Name: ", selected_item.get("name", "Unknown")),
                ("Category: ", selected_item.get("category", "Unknown")),
                ("Description: ", selected_item.get(
                    "description",
                    "No description available."
                ))
            ]

            stats = selected_item.get("stats", {})

            if stats:
                details.append(("Stats:", ""))

                for stat_name, stat_value in stats.items():
                    details.append((f"{stat_name}: ", stat_value))

            if "quantity" in selected_item:
                details.append(("Quantity: ", selected_item["quantity"]))

            if str(selected_item.get("category", "")).upper() in {"CONSUMABLE", "CONSUMABLES"}:
                details.append(("Uses left:" , selected_item.get("amount", 1)))
            # Wrap text
            wrapped_lines = []

            for label, value in details:
                prefix = label
                words = str(value).split()
                current_line = prefix
                continuation_indent = details_font.size(prefix)[0]
                current_indent = 0

                for word in words:
                    test_line = (
                        current_line + word
                        if current_line == prefix
                        else current_line + " " + word
                    )

                    if details_font.size(test_line)[0] <= max_width:
                        current_line = test_line
                    else:
                        wrapped_lines.append((current_line, current_indent))
                        current_line = word
                        current_indent = continuation_indent

                wrapped_lines.append((current_line, current_indent))

            # Draw details
            for index, (line, indent) in enumerate(wrapped_lines):
                if text_y + index * line_height > panel_rect.bottom - 20:
                    break

                detail_text = details_font.render(
                    line,
                    True,
                    text_color
                )

                screen.blit(
                    detail_text,
                    (text_x + indent, text_y + index * line_height)
                )

        self.draw_basket_hover(screen, selected_item)

    def draw_basket_hover(self, screen, selected_item):
        if selected_item is None:
            return
        if str(selected_item.get("category", "")).upper() != "PLACEABLE":
            return

        capacity = PLACEABLE_DATA.get(str(selected_item.get("name", "")), {}).get("Capacity", 0)
        if capacity <= 0:
            return
        contents = selected_item.get("contents", [])
        font = pygame.font.Font(None, 18)
        size, gap, pad = 60, 6, 10

        window = pygame.Rect(
            0,0,
            min(capacity, 5) * (size + gap) - gap + pad * 2,
            ((capacity + 4) // 5) * (size + gap) - gap + 44
        )
        window.midbottom = (
            pygame.mouse.get_pos()[0],
            pygame.mouse.get_pos()[1] - 20
        )
        window.clamp_ip(screen.get_rect())

        pygame.draw.rect(
            screen,
            (40,40,50),
            window,
            border_radius=8
        )
        pygame.draw.rect(
            screen,
            (255,255,255),
            window,
            2,
            border_radius= 8
        )

        title = font.render(
            f"Fishes inside: {len(contents)} /{capacity}",
            True,
            (255,255,255)
        )
        screen.blit(
            title,
            title.get_rect(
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
            pygame.draw.rect(screen, (70, 70, 85), slot, border_radius=4)

            if index < len(contents):
                words = str(contents[index].get("name", "?")).split()[:3]
                for line, word in enumerate(words):
                    label = font.render(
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

    def draw_floating_card(self, screen, dragged_item, text_color):
        if dragged_item is None:
            return

        mouse_x, mouse_y = pygame.mouse.get_pos()
        drag_icon = get_item_icon(str(dragged_item.get("name", "")))

        if drag_icon is not None:
            card_rect = pygame.Rect(
                mouse_x + 12,
                mouse_y + 12,
                drag_icon.get_width() + 4,
                drag_icon.get_height() + 4
            )
            drag_contents = drag_icon
            contents_rect = drag_icon.get_rect(
                center = card_rect.center
            )



        else:
            card_rect = pygame.Rect(
                mouse_x + 12,
                mouse_y + 12,
                115,
                54
            )

            drag_font = pygame.font.Font(None, 15)
            item_name = str(dragged_item.get("name", "Unknown"))

            while item_name and drag_font.size(item_name + "...")[0] > card_rect.width - 12:
                item_name = item_name [:-1]

            if item_name != str(dragged_item.get("name", "Unknown")):
                item_name += "..."

            drag_contents = drag_font.render(
                item_name,
                True,
                text_color
            )
            contents_rect = drag_contents.get_rect(
                center = card_rect.center
            )
        pygame.draw.rect(
            screen,
            (25, 62, 76),
            card_rect,
            border_radius = 7
        )

        screen.blit(drag_contents, contents_rect)

        pygame.draw.rect(
            screen,
            (61, 151, 225),
            card_rect,
            2,
            border_radius= 7
        )


    def get_slot_index_at_pos(self, mouse_pos, window_rect):
        slot_width = 76
        slot_height = 76
        slot_gap = 8
        columns = 5
        rows = 4

        grid_x = window_rect.x + 300
        grid_y = window_rect.y + 90

        for slot_index in range(columns * rows):
            column = slot_index % columns
            row = slot_index // columns

            slot_rect = pygame.Rect(
                grid_x + column * (slot_width + slot_gap),
                grid_y + row * (slot_height + slot_gap),
                slot_width,
                slot_height
            )

            if slot_rect.collidepoint(mouse_pos):
                return slot_index
        
        return None

        

    def get_inv_index_at_pos(self, mouse_pos, window_rect, inventory):
        slot_index = self.get_slot_index_at_pos(
            mouse_pos,
            window_rect
        )

        if slot_index is None:
            return None

        visible_items = self.get_visible_items_by_slot(inventory)
        if slot_index not in visible_items:
            return None

        return visible_items[slot_index][0]


    def get_visible_items_by_slot(self, inventory):
        gear_categories = {
            "HEAD",
            "BODY",
            "RING",
            "BOOTS",
            "GEAR",
            "FISHING ROD",
            "BACKPACK",
            "PLACEABLE"
        }

        consumable_categories = {
            "CONSUMABLE",
            "CONSUMABLES"
        }

        visible_items = {}
        next_slot = 0

        for inventory_index, item in enumerate(inventory["plr_inv"]):
            category = str(item.get("category", "")).upper()

            if category not in gear_categories | consumable_categories:
                continue

            gear_slot = item.get("gear_slot")

            if (
                not isinstance(gear_slot, int)
                or not 0 <= gear_slot < 20
                or gear_slot in visible_items
            ):
                while next_slot in visible_items:
                    next_slot += 1
                gear_slot = next_slot

            visible_items[gear_slot] = (inventory_index, item)
            next_slot = max(next_slot, gear_slot + 1)
        return visible_items

    def rearrange_items(self, inventory, inventory_index, target_slot):
        visible_items = self.get_visible_items_by_slot(inventory)
        source_slot = next(
            (
                slot
                for slot, (item_index, _) in visible_items.items()
                if item_index == inventory_index
            ),
            None
        )
        if (
            target_slot is None
            or source_slot is None
            or target_slot == source_slot
        ):
            return False
        items = inventory["plr_inv"]
        dragged_item = items[inventory_index]
        #Swaps if target slot is occupied (Slowed + Reverb)
        if target_slot in visible_items:
            target_item = visible_items[target_slot][1]
            target_item["gear_slot"] = source_slot
        dragged_item["gear_slot"] = target_slot
        return True
        
    def equip_item(self, player_data, inventory_index, equipment_slot):
        inventory = player_data.inventory
        items = inventory["plr_inv"]
        if not 0 <= inventory_index < len(items):
            return False
        item = items[inventory_index]
        category = str(item.get("category", "")).upper()
        if category != equipment_slot.upper():
            return False
        if not player_data.valid_change_equipment(equipment_slot, item):
            return False
        new_item = items.pop(inventory_index)
        equipped_gear = inventory["equipped_gear"]
        old_item = equipped_gear.get(equipment_slot)
        equipped_gear[equipment_slot] = new_item
        if old_item is not None:
            old_item["gear_slot"] = new_item.get("gear_slot")
            player_data.add_to_inventory(old_item)
        player_data.save_inventory()
        return True

    def unequip_item(self, player_data, equipment_slot, target_slot):
        inventory = player_data.inventory
        equipped_gear = inventory["equipped_gear"]

        if target_slot is None:
            return False
        visible_items = self. get_visible_items_by_slot(inventory)
        if (
            target_slot in visible_items
            or player_data.get_gear_storage_count() >= 20
        ):
            return False

        equipped_item = equipped_gear.get(equipment_slot)

        if equipped_item is None:
            return False

        
        if not player_data.valid_change_equipment(equipment_slot):
            return False
        equipped_item["gear_slot"] = target_slot
        added = player_data.add_to_inventory(equipped_item)
        if added is False:
            return False
        equipped_gear[equipment_slot] = None
        player_data.save_inventory()
        return True


    def get_equipment_slot_at_pos(self, mouse_pos, window_rect):
        panel_rect = pygame.Rect(
            window_rect.x + 25,
            window_rect.y + 120,
            240,
            350
        )

        slot_width = 68
        slot_height = 56
        slot_gap = 6

        slot_start_y = panel_rect.centery - (
            (5 * slot_height + 4 * slot_gap) // 2
        )

        equipment_slots = ["Head", "Body", "Ring", "Boots", "Backpack"]

        for index, slot_name in enumerate(equipment_slots):
            slot_rect = pygame.Rect(
                panel_rect.x + 20,
                slot_start_y + index * (slot_height + slot_gap),
                slot_width,
                slot_height
            )

            if slot_rect.collidepoint(mouse_pos):
                return slot_name
        return None