#Acts as an Icon loader.

import pygame

from utility_manager import resource_path

ITEM_ICON_PATHS = {
    "Starter Rod" : "assets/icons/starter_rod_icon.png"
}

_icon_cache = {}



def get_item_icon(item_name, scale = 1.5):
    key = (item_name, scale)
    if key in _icon_cache:
        return _icon_cache[key]

    icon = None
    path = ITEM_ICON_PATHS.get(item_name)

    if path is not None:
        try:
            icon = pygame.image.load(
                str(resource_path(path))
                ).convert_alpha()
            if scale != 1:
                icon = pygame.transform.scale(
                    icon,
                    (
                        int(icon.get_width() * scale),
                        int(icon.get_height() * scale)
                    )
                )
        except (pygame.error, FileNotFoundError):
            icon = None

    _icon_cache[key] = icon
    return icon