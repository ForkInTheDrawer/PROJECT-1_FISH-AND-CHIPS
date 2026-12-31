#fish_index (used as the logic for fish collection discoveries)

import math
import pygame


WHITE = (255, 255, 255)
GREY = (150, 150, 160)
CARD_KNOWN_BG = (25, 62, 76)
CARD_UNKNOWN_BG = (50, 50, 60)
BORDER = (61, 151, 225)



class FishIndex:
    WINDOW_W = 820
    WINDOW_H = 580
    COLUMNS = 4
    CARD_W = 186
    CARD_H = 88
    GAP = 12

    def __init__(self, fish_data):
        self.fish_names = list(fish_data.keys())
        self.is_open = False
        self.scroll = 0
        self.window = pygame.Rect(
            0,0,
            self.WINDOW_W,
            self.WINDOW_H
        )
        self.close_rect = pygame.Rect(
            0,0,30,30
        )
        self.title_font = pygame.font.SysFont("consolas", 26, bold = True)
        self.name_font = pygame.font.SysFont("consolas", 16, bold = True)
        self.small_font = pygame.font.SysFont("consolas", 14)

    def toggle(self):
        self.is_open = not self.is_open
        self.scroll = 0

    def grid_area(self):
        return pygame.Rect(
            self.window.x + 20,
            self.window.y + 70,
            self.window.width - 40,
            self.window.height - 90
        )

    def max_scroll(self):
        rows = math.ceil(
            len(self.fish_names) / self.COLUMNS
        )
        content_height = rows * (self.CARD_H + self.GAP)
        return max(
            0,
            content_height - self.grid_area().height
        )

    def fit(self, text, font, width):
        #Shortens texts with "..."
        if font.size(text)[0] <= width:
            return text
        while text and font.size(text + "...")[0] > width:
            text = text[:-1]
        return text + "..."

    
    def draw(self, screen, counts):
        if not self.is_open:
            return
        self.window.center = screen.get_rect().center
        self.scroll = min(
            self.scroll,
            self.max_scroll()
        )

        pygame.draw.rect(
            screen,
            (30,30,30),
            self.window,
            border_radius= 8
        )
        pygame.draw.rect(
            screen,
            WHITE,
            self.window,
            2,
            border_radius= 8
        )


        caught = sum(
            1 for name in self.fish_names if counts.get(name, 0) > 0
        )

        title = self.title_font.render(
            f"Fish Index {caught}/{len(self.fish_names)}",
            True,
            WHITE
        )
        screen.blit(
            title,
            (self.window.x + 20, self.window.y + 18)
        )

        self.close_rect = pygame.Rect(
            self.window.right - 44,
            self.window.y + 14,
            30,
            30
        )
        pygame.draw.rect(
            screen,
            (150, 60, 60),
            self.close_rect,
            border_radius= 6
        )
        exit_label = self.name_font.render("x", True, WHITE)
        screen.blit(
            exit_label,
            exit_label.get_rect(
                center = self.close_rect.center
            )
        )

        area = self.grid_area()
        previous_clip = screen.get_clip()
        screen.set_clip(area)


        for index, name in enumerate(self.fish_names):
            row, column = divmod(index, self.COLUMNS)
            card = pygame.Rect(
                area.x + column * (self.CARD_W + self.GAP),
                area.y + row * (self.CARD_H + self.GAP) - self.scroll,
                self.CARD_W,
                self.CARD_H
            )
            if not card.colliderect(area):
                continue

            count = counts.get(name, 0)
            known = count > 0

            pygame.draw.rect(
                screen,
                CARD_KNOWN_BG if known else CARD_UNKNOWN_BG,
                card,
                border_radius= 8
            )

            pygame.draw.rect(
                screen,
                BORDER,
                card,
                2,
                border_radius= 8
            )

            label = self.fit(
                name,
                self.name_font,
                self.CARD_W - 16
                ) if known else "???"
            name_text = self.name_font.render(
                label, 
                True, 
                WHITE if known else GREY
                )
            screen.blit(
                name_text, 
                name_text.get_rect(
                    midtop = (
                            card.centerx, 
                            card.y + 14
                            )
                        )
                    )

            sub = f"Caught: {count}" if known else "Not Caught..."
            sub_text = self.small_font.render(
                sub,
                True,
                (200,200,200)
            )
            screen.blit(
                sub_text,
                sub_text.get_rect(
                    midtop =(
                        card.centerx, 
                        card.y + 48
                    )
                )
            )
        screen.set_clip(previous_clip)


    def handle_event(self, event):
        if not self.is_open:
            return False
        if event.type == pygame.QUIT:
            return False

        
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.is_open = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.close_rect.collidepoint(event.pos):
                self.is_open = False

        elif event.type == pygame.MOUSEWHEEL:
            self.scroll = min(
                self.max_scroll(),
                max(0, self.scroll - event.y * 40)
            )

        return True