import pygame

settings = {
    "volume": 0.5,
    "skip_catch_minigame" : False,
    "debug_notify" : True
    }


MENU_BG = (30, 144, 255)
WHITE = (255, 255, 255)
YELLOW = (255, 255, 102)
BUTTON_BG = (25, 62, 76)
BUTTON_BORDER = (61, 151, 225)


class MainMenu:
    BUTTON_WIDTH = 260
    BUTTON_HEIGHT = 56
    GAP = 18
    HOVER_GLOW = 8 #Size increase
    LABELS = [
        "Play",
        "Settings",
        "Quit"
        ]


    def __init__(self, screen):
        self.screen = screen
        self.title_font = pygame.font.SysFont("consolas", 40, bold = True)
        self.button_font = pygame.font.SysFont("consolas", 24, bold = True)
        self.small_font = pygame.font.SysFont("consolas", 20)
        self.state = "main" #Main or settings
        self.dragging_volume = False

    #LAYOUT

    def button_rects(self):
        width, height = self.screen.get_size()
        left = int(width * 0.18)
        top = int(height * 0.5)
        return{
            name : pygame.Rect(
                left,
                top + index * (self.BUTTON_HEIGHT + self.GAP),
                self.BUTTON_WIDTH,
                self.BUTTON_HEIGHT
            )
            for index, name in enumerate(self.LABELS)
        }

    def settings_rects(self):
        width, height = self.screen.get_size()

        track = pygame.Rect(
            width // 2 - 200,
            height // 2,
            400,
            12
        )
        back = pygame.Rect(
            width // 2- 130,
            height // 2 + 200,
            260,
            self.BUTTON_HEIGHT
        )
        return track, back

    def toggle_rects(self):
        width, height = self.screen.get_size()
        return{
            "skip_catch_minigame": pygame.Rect(
                width // 2 - 240, 
                height // 2 + 50, 
                480, 
                40
                ),

            "debug_notify": pygame.Rect(
                width // 2 - 240, 
                height // 2 + 100, 
                480, 
                40
                ),
        }

    def draw_toggles(self, mouse):
        labels = {
            "skip_catch_minigame": "Skip Catch Minigame in Debug",
            "debug_notify": "Debug Mode Notification",
        }

        for key, rect in self.toggle_rects().items():
            hovered = rect.collidepoint(mouse)
            draw_rect = rect.inflate(self.HOVER_GLOW * 2, 8) if hovered else rect

            pygame.draw.rect(
                self.screen, 
                BUTTON_BG, 
                draw_rect, 
                border_radius = 8
                )
            
            pygame.draw.rect(
                self.screen, 
                BUTTON_BORDER, 
                draw_rect, 
                2, 
                border_radius = 8
                )

            state = "ON" if settings[key] else "OFF"
            text = self.small_font.render(
                f"{labels[key]}: {state}", 
                True, 
                YELLOW if hovered else WHITE
            )
            self.screen.blit(
                text,
                text.get_rect(
                    center = draw_rect.center
                )
            )




    #DRAWING THE LOGOS


    def draw_button(self, rect, label, hovered):
        if hovered:
            draw_rect = rect.inflate(self.HOVER_GLOW * 2, self.HOVER_GLOW * 2)
        else:
            draw_rect = rect

        pygame.draw.rect(
            self.screen,
            BUTTON_BG,
            draw_rect,
            border_radius= 8
        )
        pygame.draw.rect(
            self.screen,
            BUTTON_BORDER,
            draw_rect,
            2,
            border_radius= 8
        )

        color = YELLOW if hovered else WHITE
        text = self.button_font.render(label, True, color)
        self.screen.blit(
            text,
            text.get_rect(
                center = draw_rect.center
            )
        )

    def draw_title(self, text):
        width, height = self.screen.get_size()
        title = self.title_font.render(text, True, WHITE)
        self.screen.blit(
            title,
            title.get_rect(
                center = (
                    width // 2,
                    int(height * 0.25)
                )
            )
        )

    def draw_main(self, mouse, title = "FISH N' CHIPS!"):
        self.draw_title(title)
        for name, rect in self.button_rects().items():
            self.draw_button(rect, name, rect.collidepoint(mouse))

    def draw_settings(self, mouse):
        width, height = self.screen.get_size()
        self.draw_title("Settings")

        track, back = self.settings_rects()
        volume = settings["volume"]

        pygame.draw.rect(
            self.screen,
            (70, 70, 85),
            track,
            border_radius= 10
        )
        filled = track.copy()
        filled.width = round(track.width * volume)
        pygame.draw.rect(
            self.screen,
            BUTTON_BORDER,
            filled,
            border_radius=6
        )

        knob_x = track.x + round(track.width * volume)
        knob_color = YELLOW if self.dragging_volume or track.inflate(0, 30).collidepoint(mouse) else WHITE
        pygame.draw.circle(
            self.screen,
            knob_color,
            (knob_x, track.centery),
            12
        )

        label = self.small_font.render(
            f"Volume: {round(volume * 100)} %",
            True,
            WHITE
        )
        self.screen.blit(
            label,
            label.get_rect(
                midbottom = (
                    width // 2,
                    track.y - 18
                )
            )
        )

        self.draw_toggles(mouse)
        self.draw_button(
            back,
            "Back",
            back.collidepoint(mouse)
        )

    #EVENTS

    def set_volume_from(self, x):
        track, _ = self.settings_rects()
        settings["volume"] = min(1.0, max (0.0, (x - track.x) / track.width))

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return "quit"

        if self.state == "main":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                rects = self.button_rects()
                if rects["Play"].collidepoint(event.pos):
                    return "play"
                if rects["Settings"].collidepoint(event.pos):
                    self.state = "settings"
                elif rects["Quit"].collidepoint(event.pos):
                    return "quit"
            return None

        #Settings Screen

        track, back = self.settings_rects()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = "main"

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if back.collidepoint(event.pos):
                self.state = "main"
            
            elif any(rect.collidepoint(event.pos) for rect in self.toggle_rects().values()):
                for key, rect in self.toggle_rects().items():
                    if rect.collidepoint(event.pos):
                        settings[key] = not settings[key]

            
            elif track.inflate(0, 30).collidepoint(event.pos):
                self.dragging_volume = True
                self.set_volume_from(event.pos[0])

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging_volume = False

        elif event.type == pygame.MOUSEMOTION and self.dragging_volume:
            self.set_volume_from(event.pos[0])

        return None

def run_main_menu(screen, clock):
    menu = MainMenu(screen)

    while True:
        clock.tick(60)

        for event in pygame.event.get():
            result = menu.handle_event(event)
            if result == "play":
                return True
            if result == "quit":
                return False

        mouse = pygame.mouse.get_pos()
        screen.fill(MENU_BG)

        if menu.state == "main":
            menu.draw_main(mouse)
        else:
            menu.draw_settings(mouse)

        pygame.display.flip()

