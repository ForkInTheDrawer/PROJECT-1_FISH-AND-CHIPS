# Shopping stuffs

import pygame
from classes.ui_handling.button import Button, ScrollList



class ShopWindow:
    def __init__(self, stock = None):

        self.rect = pygame.Rect(200,150,800,500)
        self.stock = stock or []

        self.title_font = pygame.font.Font(None, 48)
        self.info_font = pygame.font.Font(None, 25)
        self.item_font = pygame.font.Font(None, 23)
        self.small_font = pygame.font.Font(None, 19)

        self.scroll_list = ScrollList(
            pygame.Rect(
                self.rect.x + 40,
                self.rect.y + 130,
                self.rect.width - 100,
                self.rect.height - 200
            ),
            row_height = 110
        )
        self.scroll_list.set_row_count(len(self.stock))

    def reroll_button_rect(self):
        return pygame.Rect(
            self.rect.centerx - 130,
            self.rect.bottom - 55,
            260,
            40
        )
    
    def set_stock(self, stock):
        self.stock = stock or []
        self.scroll_list.set_row_count(len(self.stock))

    def draw(self, screen, seconds_left = None, reroll_cost = None):
        pygame.draw.rect(screen, (90, 118, 125), self.rect)
        pygame.draw.rect(screen, (125, 97, 90), self.rect, 4)

        #Title of the shop
        title = self.title_font.render(
            "FISHING SHOP",
            True,
            (255,255,255)
        )

        screen.blit(
            title,
            title.get_rect(
                center = (self.rect.centerx, self.rect.y + 55)
            )
        )

        #Restock Countdown
        if seconds_left is None:
            info_text = "AVAILABLE ITEMS:"
        else:
            minutes, seconds = divmod(seconds_left, 60)
            info_text = f"RESTOCKS IN: {minutes}:{seconds:02d}"
        
        info = self.info_font.render(
            info_text,
            True,
            (230,230,230)
        )

        screen.blit(
            info,
            info.get_rect(
                center = (self.rect.centerx, self.rect.y + 105)
            )
        )

        #Row Cut-Off
        self.scroll_list.start_clip(screen)

        for index, item_rect in self.scroll_list.get_visible_rows():
            item = self.stock[index]
            in_stock = (
                item.get("in_stock", True)
                and item.get("stock_left", 1) > 0
            )

            #Available/Unavailable items formatting:
            if in_stock:
                card_color = (49,80, 85)
                border_color = (180, 180, 180)
                name_color = (255,255,255)
                rarity_color = (230, 220, 150)
                price_color = (120,255,150)
                stats_color = (220,220,220)

            else:
                card_color = (60, 66, 68)
                border_color = (110,110,110)
                name_color = (150,150,150)
                rarity_color =(130,130,130)
                price_color = (130,130,130)
                stats_color = (120,120,120)

            pygame.draw.rect(screen, card_color, item_rect)
            pygame.draw.rect(screen, border_color, item_rect, 2)

            name = self.item_font.render(
                item["name"], True, name_color
            )

            rarity = self.small_font.render(
                item["rarity"], True, rarity_color
            )

            price = self.item_font.render(
                f"${item['price']}", True, price_color
            )

            stats_text = ", ".join(
                f"{stat} : {value}"
                for stat, value in item["stats"].items()
            )

            stats = self.small_font.render(
                stats_text,
                True,
                stats_color
            )

            screen.blit(name, (item_rect.x + 12, item_rect.y + 10))
            #STOCK COUNTER!!!

            if "stock_left" in item:
                stock_text = self.small_font.render(
                    f"Stock:{item['stock_left']}",
                    True,
                    name_color
                )
                screen.blit(
                    stock_text,
                    stock_text.get_rect(
                        topright = (item_rect.right - 15, item_rect.y + 10)
                    )
                )


            screen.blit(rarity, (item_rect.x + 12, item_rect.y + 36))
            screen.blit(stats, (item_rect.x + 12, item_rect.y + 62))

            #Description

            description = str(item.get("description", ""))
            max_width = item_rect.width - 30

            if description:
                if self.small_font.size(description)[0] > max_width:
                    shown = description
                    while shown and self.small_font.size(shown + "...")[0]:
                        shown = shown[:-1]
                        description = shown + "..."

                description_y = item_rect.y + (80 if item.get("stats") else 62)
                description_text = self.small_font.render(
                    description, True, stats_color
                )

                screen.blit(description_text, (item_rect.x + 12, description_y))

            screen.blit(
                price,
                price.get_rect(
                    midright = (
                        item_rect.right - 15 , item_rect.centery
                    )
                )
            )
        self.scroll_list.end_clip(screen)
        self.scroll_list.draw_scrollbar(screen)

        #Reroll button
        if reroll_cost is not None:
            button_rect = self.reroll_button_rect()
            hovered = button_rect.collidepoint(pygame.mouse.get_pos())

            pygame.draw.rect(
                screen,
                (70, 150, 120) if hovered else (49, 110, 90),
                button_rect,
                border_radius = 6
            )

            pygame.draw.rect(
                screen,
                (180,180,180),
                button_rect,
                2,
                border_radius= 6
            )

            label = self.item_font.render(
                f"REROLL ({reroll_cost} CHIPS)",
                True,
                (255,255,255)
            )
            screen.blit(label, label.get_rect(center = button_rect.center))

    def handle_event(self, event):
        #Mouse wheel Does the work

        if self.scroll_list.handle_event(event):
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.reroll_button_rect().collidepoint(event.pos):
                return "reroll"

            index = self.scroll_list.get_row_at_pos(event.pos)

            if index is not None:
                item = self.stock[index]

                sold_out = item.get("stock_left", 1 ) <= 0

                if item.get("in_stock", True) and not sold_out:
                    return {
                        key: value
                        for key, value in item.items()
                        if key not in  ("in_stock", "stock_left")
                    }
        return None

