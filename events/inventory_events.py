import pygame


def handle_lock_click(event, inventory_window, player_data, screen):
    items = player_data.inventory["plr_inv"]

    if inventory_window.active_tab == "Gear":
        window_rect = pygame.Rect(
            0,0,
            inventory_window.width,
            inventory_window.height
        )
        window_rect.center = screen.get_rect().center
        inventory_index = inventory_window.gear_window.get_inv_index_at_pos(
            event.pos,
            window_rect,
            player_data.inventory
        )
    else:
        slot_index = inventory_window.get_slot_index_at_position(
            event.pos,
            screen
        )
        inventory_index = inventory_window.get_inv_index_at_slot(slot_index)

    if inventory_index is not None and inventory_index < len(items):
        item = items[inventory_index]
        item["locked"] = not item.get("locked", False)
        player_data.save_inventory()


