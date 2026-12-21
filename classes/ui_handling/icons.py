#Acts as an Icon loader.

import pygame

from utility_manager import resource_path

_icon_cache = {}

def get_icon_path(item_name):
    file_name = item_name.lower().replace("'", "").replace(" ", "_")
    return f"assets/icons/{file_name}_icon.png"



def get_item_icon(item_name, scale = 1.5):
    key = (item_name, scale)
    if key in _icon_cache:
        return _icon_cache[key]

    icon = None

    try:
        icon = pygame.image.load(
            str(resource_path(get_icon_path(item_name)))
        ).convert_alpha()

        if scale != 1:
            icon = pygame.transform.scale(
                icon,
                (
                    int(icon.get_width() * scale),
                    int(icon.get_height() * scale) 
                )
            )
    except(pygame.error, FileNotFoundError):
        icon = None

    _icon_cache[key] = icon
    return icon
