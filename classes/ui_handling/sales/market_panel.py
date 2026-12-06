#Linked with fish Market.
#Lists the price swing


import pygame

from classes.fishing import fish_prices, fish_market
from classes.ui_handling.button import ScrollList, Button

class MarketPanel:
    def __init__(self):
        self.width = 190
        self.height = 500

        self.bg_color = (16,43,58)
        self.border_color = (115, 226, 208)
        self.text_color = (244, 231, 197)
        self.row_color = (28, 60, 72)

        self.up_color = (120, 255, 150)
        self.down_color = (255, 100, 100)
        self.flat_color = (180, 180, 180)

        self.title_font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 22)
        self.row_font = pygame.font.Font(None, 26)

        self.rect = pygame.Rect(
            0,0,
            self.width,
            self.height
        )

        self.scroll_list = ScrollList(
            pygame.Rect( 0,0, 150, 390),
            row_height = 56,
            row_gap = 6
        )

        #Reroll Button
        self.reroll_button = Button(
            f"REROLL ({fish_market.market.reroll_cost} CHIPS)",
            (255,255,255),
            pygame.Rect(
                0,0,
                self.width - 28, 38
            ),
            (49, 110, 90),
            (70, 150, 120),
            border_radius= 6
        )
        self.reroll_button.font = pygame.font.Font(None, 22)

    def get_rarities_in_inv(self, player_data):
        owned = {
            item.get("rarity")
            for item in player_data.inventory["plr_inv"]
            if str(item.get("category", "")).upper() == "FISH"        
            }

        return [rarity for rarity in fish_prices.RARITY_PRICE if rarity in owned]

    def handle_event (self, event):
        if self.reroll_button.is_clicked(event):
            return "reroll"
        return self.scroll_list.handle_event(event)

    def get_reroll_button_rect(self):
        return pygame.Rect(
            self.rect.x + 14,
            self.rect.bottom - 52,
            self.width - 28,
            38
        )


    def draw_direction(self, screen, center, direction, color):
        x, y = center

        if direction > 0:
            points = [
                (x, y - 6),
                (x-6, y+5),
                (x+6, y+5)
                ]
        elif direction < 0:
            points = [
                (x- 6, y -5),
                (x + 6, y -5),
                (x, y + 6)
            ]
        else:
            pygame.draw.rect(
                screen, 
                color, 
                pygame.Rect(
                    x-6, y-1,
                    12, 3
                ))
            return

        pygame.draw.polygon(screen, color, points)

    def draw(self, screen,sell_menu_rect, player_data):
        market = fish_market.market

        self.height = sell_menu_rect.height
        self.rect.size = (self.width, self.height)
        self.rect.topleft = (
            max(6, sell_menu_rect.left - self.width - 16),
            sell_menu_rect.y
        )

        pygame.draw.rect(screen, self.bg_color, self.rect, border_radius = 10)
        pygame.draw.rect(screen, self.border_color, self.rect, 3, border_radius= 10)

        title = self.title_font.render(
            "FISH MARKET",
            True,
            self.text_color
        )

        screen.blit(
            title,
            title.get_rect(
                center = (self.rect.centerx, self.rect.y + 30)
            )
        )

        minutes, seconds = divmod(market.get_seconds_left(), 60)
        countdown = self.small_font.render(
            f"Next Change: {minutes}:{seconds:02d}",
            True,
            (200,200,200)
        )
        screen.blit(
            countdown, 
            countdown.get_rect(
                center = (
                    self.rect.centerx,
                    self.rect.y + 58
                )
            ))
        
        #Reroll Button
        self.reroll_button.rect.topleft = (self.rect.x + 14, self. rect.bottom - 52)
        self.reroll_button.draw(screen)
        
        rarities = self.get_rarities_in_inv(player_data)

        self.scroll_list.rect.topleft = (self.rect.x + 14, self.rect.y + 85)
        self.scroll_list.rect.height = self.rect.height - 85 - 70
        self.scroll_list.set_row_count(len(rarities))

        if not rarities:
            for line_number, line in enumerate(("Catch some fish", "to see the", "prices here!")):
                text = self.small_font.render(
                    line, True, (200,200,200))
                screen.blit(
                    text,
                    text.get_rect(
                        center = (
                            self.rect.centerx, self.rect.centery + line_number * 24
                        )
                    )
                )
            return

        self.scroll_list.start_clip(screen)

        for index, row_rect in self.scroll_list.get_visible_rows():
            rarity = rarities[index]
            multiplier = market.get_multiplier(rarity)
            percent = round((multiplier - 1) * 100)

            if percent > 0:
                direction, color = 1, self.up_color
            elif percent < 0:
                direction, color = -1, self.down_color
            else:
                direction, color = 0, self.flat_color

            pygame.draw.rect(screen, self.row_color, row_rect, border_radius = 6)
            pygame.draw.rect(screen, self.border_color, row_rect, 1, border_radius = 6)

            name = self.row_font.render(rarity, True, self.text_color)
            screen.blit(
                name,
                (row_rect.x + 10, row_rect.y + 8)
            )

            percent = round((multiplier -1 ) * 100)
            percent_text = self.row_font.render(
                f"{percent:+d}%",
                True,
                color
            )

            self.draw_direction(screen, (row_rect.x + 18, row_rect.y + 38), direction, color)
            screen.blit(percent_text, (row_rect.x + 34, row_rect.y + 30))

        self.scroll_list.end_clip(screen)
        self.scroll_list.draw_scrollbar(screen)