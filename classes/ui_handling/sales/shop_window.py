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
            row_height = 90
        )
        self.scroll_list.set_row_count(len(self.stock))

    def set_stock(self, stock):
        self.stock = stock or []
        self.scroll_list.set_row_count(len(self.stock))

    def draw(self, screen):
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

        info = self.info_font.render(
            "AVAILABLE ITEMS",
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
            in_stock = item.get("in_stock", True)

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
            screen.blit(rarity, (item_rect.x + 12, item_rect.y + 36))
            screen.blit(stats, (item_rect.x + 12, item_rect.y + 62))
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

    def handle_event(self, event):
        #Mouse wheel Does the work

        if self.scroll_list.handle_event(event):
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            index = self.scroll_list.get_row_at_pos(event.pos)

            if index is not None:
                item = self.stock[index]

                if item.get("in_stock", True):
                    return {
                        key: value
                        for key, value in item.items()
                        if key != "in_stock"
                    }
        return None

