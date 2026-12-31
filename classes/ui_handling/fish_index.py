import math
import pygame

from classes.ui_handling.button import ScrollList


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
        self.window = pygame.Rect(0, 0, self.WINDOW_W, self.WINDOW_H)
        self.close_rect = pygame.Rect(0, 0, 30, 30)
        self.title_font = pygame.font.SysFont("consolas", 26, bold = True)
        self.name_font = pygame.font.SysFont("consolas", 16, bold = True)
        self.small_font = pygame.font.SysFont("consolas", 14)

        #Your ScrollList from button.py (one row = one line of cards)
        self.scroll_list = ScrollList(
            pygame.Rect(0, 0, 0, 0),
            row_height = self.CARD_H,
            row_gap = self.GAP,
            scroll_speed = 40
        )

    def toggle(self):
        self.is_open = not self.is_open
        self.scroll_list.scroll_offset = 0

    def row_count(self):
        return math.ceil(len(self.fish_names) / self.COLUMNS)

    def fit(self, text, font, width):
        #Shortens text with "..." so it fits inside a card
        if font.size(text)[0] <= width:
            return text
        while text and font.size(text + "...")[0] > width:
            text = text[:-1]
        return text + "..."

    def draw(self, screen, counts):
        if not self.is_open:
            return

        self.window.center = screen.get_rect().center

        pygame.draw.rect(screen, (30, 30, 40), self.window, border_radius = 12)
        pygame.draw.rect(screen, WHITE, self.window, 2, border_radius = 12)

        caught = sum(1 for name in self.fish_names if counts.get(name, 0) > 0)
        title = self.title_font.render(
            f"Fish Index  {caught}/{len(self.fish_names)}", True, WHITE
        )
        screen.blit(title, (self.window.x + 20, self.window.y + 18))

        self.close_rect = pygame.Rect(self.window.right - 44, self.window.y + 14, 30, 30)
        pygame.draw.rect(screen, (150, 60, 60), self.close_rect, border_radius = 6)
        x_label = self.name_font.render("X", True, WHITE)
        screen.blit(x_label, x_label.get_rect(center = self.close_rect.center))

        #Grid area for the scroll list
        self.scroll_list.rect = pygame.Rect(
            self.window.x + 20,
            self.window.y + 70,
            self.window.width - 40,
            self.window.height - 90
        )
        self.scroll_list.set_row_count(self.row_count())

        self.scroll_list.start_clip(screen)

        for row_index, row_rect in self.scroll_list.get_visible_rows():
            for column in range(self.COLUMNS):
                index = row_index * self.COLUMNS + column
                if index >= len(self.fish_names):
                    break

                name = self.fish_names[index]
                count = counts.get(name, 0)
                known = count > 0

                card = pygame.Rect(
                    row_rect.x + column * (self.CARD_W + self.GAP),
                    row_rect.y,
                    self.CARD_W,
                    self.CARD_H
                )

                pygame.draw.rect(
                    screen,
                    CARD_KNOWN_BG if known else CARD_UNKNOWN_BG,
                    card,
                    border_radius = 8
                )
                pygame.draw.rect(screen, BORDER, card, 2, border_radius = 8)

                label = self.fit(name, self.name_font, self.CARD_W - 16) if known else "???"
                name_text = self.name_font.render(label, True, WHITE if known else GREY)
                screen.blit(name_text, name_text.get_rect(midtop = (card.centerx, card.y + 14)))

                sub = f"Caught: {count}" if known else "Not caught yet"
                sub_text = self.small_font.render(sub, True, (200, 200, 200))
                screen.blit(sub_text, sub_text.get_rect(midtop = (card.centerx, card.y + 48)))

        self.scroll_list.end_clip(screen)
        self.scroll_list.draw_scrollbar(screen)

    def handle_event(self, event):
        #Returns True when the open window uses the event, so the game ignores it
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
            self.scroll_list.handle_event(event)

        return True