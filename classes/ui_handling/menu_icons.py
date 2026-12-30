import pygame


from classes.ui_handling.icons import get_item_icon

class MenuIcons:

    BUTTONS = ["Inventory", "Fish Index", "Settings"]
    SIZE = 56
    GAP = 12
    MARGIN = 16


    def __init__(self):
        self.font = pygame.font.Font(None, 16)
        self.rects = {}

    def layout(self, screen):
        total = len(self.BUTTONS) * self.SIZE + (len(self.BUTTONS) - 1) * self.GAP

        top = screen.get_height() //2 - total // 2
        self.rects = {}

        for index, name in enumerate(self.BUTTONS):
            self.rects[name] = pygame.Rect(
                self.MARGIN,
                top + index * (self.SIZE + self.GAP),
                self.SIZE,
                self.SIZE
            )

    def draw(self, screen):
        self.layout(screen)

        for name, rect in self.rects.items():
            pygame.draw.rect(
                screen,
                (25, 62, 76),
                rect,
                border_radius= 8
            )
            pygame.draw.rect(
                screen,
                (61, 151, 225),
                rect,
                2,
                border_radius= 8
            )

            icon = get_item_icon(name, 1.5)
            if icon is not None:
                screen.blit(
                    icon,
                    icon.get_rect(
                        center = rect.center
                    )
                )
            else:
                label = self.font.render(name, True, (255,255,255))
                screen.blit(
                    label,
                    label.get_rect(
                    center= rect.center
                    )
                )

    def clicked(self, pos):
        for name, rect in self.rects.items():
            if rect.collidepoint(pos):
                return name
        return None
        