#fishing_minigame: Logic for the minigame when ur catching fishes


import random
import pygame


DIFFICULTY = {
    "Common" : 1.0,
    "Rare" : 1.1,
    "Epic" : 1.2,
    "Legendary" : 1.4,
    "Endangered" : 1.8,
    "APEX" : 1.8,
    "SECRET" : 2.0
}

#Uses a Tension Minigame (Got the idea from fisch)
class FishingMinigame:
    BAR_W = 500
    BAR_H = 36


    def __init__(self, rarity):
        self.rarity = rarity
        level = DIFFICULTY.get(rarity, 1.0)

        self.zone_width = 0.28 / level
        self.zone_speed = 0.18 * level
        self.zone_pos = 0.4
        self.zone_target = random.random()

        self.marker_pos = 0.4
        self.marker_speed = 0.0

        self.progress = 0.3 # Patience Meter.  1 = Caught, 0 = Lost
        self.grace = 0.75 #Seconds before progress can change
        self.font = pygame.font.Font(None, 30)


    def marker_inside(self):
        return abs(self.marker_pos - self.zone_pos) <= self.zone_width / 2


    def update(self, dt, holding):

        #Marker Logic (MArker Drift)
        self.marker_speed += (10.0 if holding else -10.0) * dt
        self.marker_speed = max(
            -0.9,
            min(0.9, self.marker_speed)
        )
        self.marker_pos += self.marker_speed * dt
        if self.marker_pos <= 0 or self.marker_pos >= 1:
            self.marker_pos = max( 0, min (1, self.marker_pos))
            self.marker_speed = 0

        #green Zone Logic
        half = self.zone_width / 2
        step = self.zone_speed * dt
        difference = self.zone_target - self.zone_pos
        if abs(difference) <= step:
            self.zone_target = random.uniform (half, 1 - half)
        else:
            self.zone_pos += step if difference > 0 else -step

        if self.grace > 0:
            self.grace -= dt
            return None

        self.progress += (0.25 if self.marker_inside() else -0.10) * dt
        if self.progress >= 1:
            return "caught"
        if self.progress <= 0:
            return "lost"

    def draw(self, screen):
        bar = pygame.Rect(0,0, self.BAR_W, self.BAR_H)
        bar.center = (
            screen.get_width() // 2 ,
            screen.get_height() - 180
        )

        panel = bar.inflate(40, 100)
        pygame.draw.rect(
            screen,
            (30, 30, 40),
            panel,
            border_radius= 12
        )
        pygame.draw.rect(
            screen,
            (255,255,255),
            panel,
            2,
            border_radius= 12
        )

        title = self.font.render(
            f"Hold Left Click! ({self.rarity})",
            True,
            (255,255,255)
        )
        screen.blit(
            title,
            title.get_rect(
                midbottom = (
                    bar.centerx,
                    bar.y -8
                )
            )
        )

        pygame.draw.rect(
            screen,
            (70, 70, 85),
            bar,
            border_radius= 6
        )

        zone = pygame.Rect(
            0,
            bar.y,
            round(
                self.zone_width * bar.width
            ),
            bar.height
        )
        zone.centerx = bar.x + round(self.zone_pos * bar.width)
        pygame.draw.rect(
            screen,
            (70, 200, 120),
            zone.clip(bar)
        )


        marker_x = bar.x + round(self.marker_pos * bar.width)
        color = (255, 255, 102) if self.marker_inside() else (255, 90, 90)
        pygame.draw.rect(
            screen,
            color,
            (marker_x - 4,
            bar.y - 4,
            8,
            bar.height + 8)
        )


        meter = pygame.Rect(
            bar.x,
            bar.bottom + 14,
            bar.width,
            14
        )
        pygame.draw.rect(
            screen,
            (70, 70 , 85),
            meter,
            border_radius = 6
        )
        filled = meter.copy()
        filled.width = round( meter.width * max(0, min (1, self.progress)))
        pygame.draw.rect(
            screen,
            (61, 151, 255),
            filled,
            border_radius = 6
        )



# Testing
if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((900, 600))
    clock = pygame.time.Clock()
    rarities = list(DIFFICULTY)
    index = 0
    game = FishingMinigame(rarities[index])
    running = True

    while running:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_7:
                index = event.key - pygame.K_1
                game = FishingMinigame(rarities[index])

        result = game.update(dt, pygame.mouse.get_pressed()[0])
        if result:
            print(result)
            game = FishingMinigame(rarities[index])

        screen.fill((30, 144, 255))
        game.draw(screen)
        pygame.display.flip()

    pygame.quit()
