import pygame


def handle_click(event, inventory_window, player_data, screen):
    items = player_data.inventory["plr_inv"]

    if inventory_window.active_tab == "Gear":
        window_rect = pygame.Rect(
            0,0,
            inventory_window.width,
            inventory_window.height
        )
        pass

    # NOTE: WORK ON THIS NEXT. THE SAVING ISNT DONE YET!!