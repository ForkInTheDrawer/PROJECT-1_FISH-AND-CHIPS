import pygame

from utility_manager import format_short


PANEL_BG = (16, 43, 58)
PANEL_BORDER = (115, 226, 208)
TEXT_GOLD = (255, 213, 141)

class HUD:
    def __init__(self, font, small_font, version):
        self.font =font
        self.small_font = small_font
        self.version = version

    def draw(self, screen, player_data, width, height):
        self.draw_title(screen)
        self.draw_stats(screen, player_data, width)
        self.draw_effects(screen, player_data, height)

    def draw_title(self, screen):
        title_text = self.font.render(
            f"FISH N' CHIPS V{self.version}",
            True,
            (244, 231, 197)
        )
        title_rect = title_text.get_rect(topleft = (20, 20))

        pygame.draw.rect(
            screen,
            PANEL_BG,
            title_rect.inflate(20, 16),
            border_radius = 8
        )

        pygame.draw.rect(
            screen,
            PANEL_BORDER,
            title_rect.inflate(20, 26),
            3,
            border_radius = 8
        )

        screen.blit(
            title_text, title_rect
        )

    def draw_stats(self, screen, player_data, width):
        cash_text = self.font.render(
            f"CASH: {format_short(player_data.cash)}",
            True,
            TEXT_GOLD
        )
        chips_text = self.font.render(
            f"CHIPS: {format_short(player_data.chips)}",
            True,
            TEXT_GOLD
        )

        chips_rect = chips_text.get_rect(
            topright = (width - 20, 20)
        )
        cash_rect = cash_text.get_rect(
            topright = (chips_rect.left - 20, 20)
        )

        stats_background = cash_rect.union(chips_rect).inflate(24, 16)
        pygame.draw.rect(
            screen,
            PANEL_BG,
            stats_background,
            border_radius = 8
        )
        pygame.draw.rect(
            screen,
            PANEL_BORDER,
            stats_background,
            3,
            border_radius=8
        )

        screen.blit(cash_text, cash_rect)
        screen.blit(chips_text, chips_rect)

        #Hover Tooptip

        mouse_pos = pygame.mouse.get_pos()
        tooltip_val = None

        if cash_rect.inflate(24, 16).collidepoint(mouse_pos):
            tooltip_val = f"CASH: {player_data.cash:,}"
        elif chips_rect.inflate(24, 16).collidepoint(mouse_pos):
            tooltip_val = f"CHIPS: {player_data.chips:,}"

        if tooltip_val is not None:
            tooltip_text = self.small_font.render(
                tooltip_val,
                True,
                (255,255,255),
            )
            tooltip_rect = tooltip_text.get_rect(
                topleft = (mouse_pos[0] + 12, mouse_pos[1] + 12)
            )

            pygame.draw.rect(
                screen,
                PANEL_BG,
                tooltip_rect.inflate(12, 8),
                border_radius = 5
            )

            pygame.draw.rect(
                screen,
                (155, 226, 208),
                tooltip_rect.inflate(12, 8),
                2,
                border_radius= 5
            )
            screen.blit(tooltip_text, tooltip_rect)


    def draw_effects(self, screen, player_data, height):
        active_effects = player_data.inventory["active_effects"]

        for index, effect in enumerate(active_effects):
            row, col = divmod(index, 5)
            effect_icon_rect = pygame.Rect(
                20 + col * 44,
                height - 60 - row * 44,
                40,
                40
            )

            pygame.draw.rect(
                screen,
                (55, 72, 76),
                effect_icon_rect,
                border_radius=8
            )

            pygame.draw.rect(
                screen,
                (180, 177, 201),
                effect_icon_rect,
                2,
                border_radius= 6
            )

            timer_text = self.small_font.render(
                f"{round(effect['remaining'])}",
                True,
                (255, 255,255)
            )
            timer_rect = timer_text.get_rect(
                midbottom = (effect_icon_rect.centerx, effect_icon_rect.bottom - 2)
            )
            screen.blit(timer_text, timer_rect)

            #Hover tooltip on effect stat

            if effect_icon_rect.collidepoint(pygame.mouse.get_pos()):
                effect_name = effect.get("stat", "Unknown")
                effect_value = effect.get("value", 0)
                tooltip_text = self.small_font.render(
                    f"{effect_name} + {effect_value}",
                    True,
                    (255,255,255)
                )

                mouse_x, mouse_y = pygame.mouse.get_pos()
                tooltip_rect = tooltip_text.get_rect(
                    topleft=(mouse_x + 12, mouse_y + 12)
                )
                pygame.draw.rect(
                    screen, PANEL_BG, tooltip_rect.inflate(12, 8), border_radius=5
                )
                screen.blit(tooltip_text, tooltip_rect)