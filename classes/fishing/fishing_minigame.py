#fishing_minigame: LBETTER VERSION KINDA LIKE OSU BUT U DONT HAVE TO CLICK LOL


import math
import random
import pygame

# 1.0 = Common

DIFFICULTY = {
    "Common" : 1.0,
    "Rare" : 1.1,
    "Epic" : 1.2,
    "Legendary" : 1.4,
    "Endangered": 1.8,
    "APEX": 1.82,
    "SECRET": 2.0
}

PANEL_BG = (30, 30, 40)
WHITE = (255, 255, 255)
GREEN = (70, 200, 120)
BLUE = (61, 151, 225)
RED = (220, 70, 70)


class CircleMinigame:
    PANEL_W = 360
    PANEL_H = 300
    CURSOR_R = 10 #Cursor
    BASE_RADIUS = 25
    MIN_RADIUS = 15 #Limit of smallness in the radius
    BASE_SPEED = 110 #Speed base
    SPEED_CAP = 300 #Speed cap
    TRAIL_LEN = 14

    def __init__(self, rarity, screen_size):
        self.rarity = rarity
        level = DIFFICULTY.get(rarity, 1.0)

        self.radius = max(
            self.MIN_RADIUS,
            round(self.BASE_RADIUS / level)
        )

        self.max_speed = min(
            self.SPEED_CAP,
            self.BASE_SPEED * level
        )

        #Minigame Area window
        self.panel = pygame.Rect(
            0,0,
            self.PANEL_W,
            self.PANEL_H
        )
        self.panel.center = (
            screen_size[0] // 2,
            screen_size[1] // 2 - 40
        )
        self.play = pygame.Rect(
            self.panel.x + 16,
            self.panel.y + 50,
            self.panel.width - 32,
            self.panel.height - 66
        )

        self.meter = pygame.Rect(
            self.panel.x,
            self.panel.bottom + 14,
            self.panel.width,
            14
            )

        #Green Circle (Catch Zone)

        self.center = pygame.Vector2(
            random.uniform(
                self.play.left + self.radius,
                self.play.right - self.radius
            ),
            random.uniform(
                self.play.top + self.radius,
                self.play.bottom - self.radius
            )
        )
        angle = random.uniform(0,2 * math.pi)
        self.direction = pygame.Vector2(math.cos(angle), math.sin(angle))
        self.turn_timer = random.uniform(0.5, 1.4)


        #Mood (Speed Change) -> 1.0 normal, 0.0 stop, 1.5, fast, 0.4 slow

        self.speed_factor = 1.0
        self.speed_target = 1.0
        self.mood_timer = random.uniform(0.5, 1.4)

        self.trail = []
        self.progress = 0.3
        self.grace = 0.75
        self.font = pygame.font.SysFont("consolas", 28)
        self.title_font = pygame.font.SysFont("consolas", 28, bold = True)

    def start(self):
        pygame.mouse.set_visible(False) #Cursor will be hidden during the minigame bc it will be replaced with the circle

    def end(self):
        pygame.mouse.set_visible(True)

    def update(self, dt, mouse_pos):
        #Returns Caught Lost or Noen while playing the minigame

        mouse = pygame.Vector2(mouse_pos)

        #Mood Swings:

        self.mood_timer -= dt
        if self.mood_timer <= 0:
            self.speed_target = random.choice([1.0, 0.0, 1.5, 0.4]) #Speed change
            self.mood_timer = random.uniform(0.5, 1.4) #Duration of the speed
        self.speed_factor += (self.speed_target - self.speed_factor) * min(1.0, dt * 4)


        #Random Turning of green circle
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            angle = random.uniform(0, 2 * math.pi)
            self.direction = pygame.Vector2(math.cos(angle), math.sin(angle)) #Determines where it aims
            self.turn_timer = random.uniform(0.5, 1.4) #How long theyll stay in that course

        #Move and bounce off the edge
        self.center += self.direction * self.max_speed * self.speed_factor * dt
        left = self.play.left + self.radius
        right = self.play.right - self.radius
        top = self.play.top + self.radius
        bottom = self.play.bottom - self.radius

        if self.center.x < left:
            self.center.x = left
            self.direction.x = abs(self.direction.x)
        elif self.center.x > right:
            self.center.x = right
            self.direction.x = -abs(self.direction.x)
        if self.center.y < top:
            self.center.y = top
            self.direction.y = abs(self.direction.y)
        elif self.center.y > bottom:
            self.center.y = bottom
            self.direction.y = -abs(self.direction.y)

        #Cursor Trail
        self.trail.append(mouse)
        if len(self.trail) > self.TRAIL_LEN:
            self.trail.pop(0)

        #Patience Meter

        if self.grace > 0:
            self.grace -= dt
            return None

        inside = self.center.distance_to(mouse) <= self.radius
        in_panel = self.panel.collidepoint(mouse_pos)

        if not in_panel:
            self.progress -= 0.20 * 1.2 * dt #20% faster drain

        elif inside:
            self.progress += 0.30 * dt #30% faster gain

        else:
            self.progress -= 0.20 * dt #Normal drain


        self.progress = max(0.0, min(1.0, self.progress))
        if self.progress >= 1:
            return "caught"
        if self.progress <= 0:
            return "lost"
        return None


    def draw(self, screen, mouse_pos):
        #Panel Drawing

        pygame.draw.rect(
            screen, 
            PANEL_BG, 
            self.panel, 
            border_radius = 12
        )
        
        pygame.draw.rect(
            screen, 
            WHITE, 
            self.panel, 
            2, 
            border_radius = 12
        )

        title = self.title_font.render(
            "Keep your cursor Inside the Circle!",
            True,
            WHITE
        )
        screen.blit(
            title,
            title.get_rect(
                midtop = (
                    self.panel.centerx,
                    self.panel.y - 60
                )
            )
        )

        pygame.draw.rect(
            screen,
            (50, 50, 62),
            self.play,
            border_radius = 8
        )

        #Green Circle Drawing

        center = (round(self.center.x), round(self.center.y))
        pygame.draw.circle(
            screen,
            GREEN,
            center,
            self.radius
        )
        pygame.draw.circle(
            screen,
            WHITE,
            center,
            self.radius,
            2
            )


        #Trail

        for index, point in enumerate(self.trail):
            t = (index + 1) / len(self.trail)
            shade = int( 70 + 140 * t)
            pygame.draw.circle(
                screen,
                (shade, shade, shade),
                (round(point.x), round(point.y)),
                max(2, round(self.CURSOR_R * t * 0.8))
            )

        #Cursor (White Circle)

        pygame.draw.circle(
            screen,
            WHITE,
            mouse_pos,
            self.CURSOR_R
        )

        #Patience meter (Red when cursor isnt in the panel)

        in_panel = self.panel.collidepoint(mouse_pos)
        pygame.draw.rect(
            screen,
            (70, 70, 85),
            self.meter,
            border_radius = 8
        )

        filled = self.meter.copy()
        filled.width = round(self.meter.width * self.progress)
        pygame.draw.rect(
            screen,
            BLUE if in_panel else RED,
            filled,
            border_radius = 8,
        )



#TESTING

if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((900, 600))
    clock = pygame.time.Clock()
    rarities = list(DIFFICULTY)
    index = 0
    game = CircleMinigame(rarities[index], screen.get_size())
    game.start()
    running = True

    while running:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_7:
                index = event.key - pygame.K_1
                game.end()
                game = CircleMinigame(rarities[index], screen.get_size())
                game.start()

        result = game.update(dt, pygame.mouse.get_pos())
        if result:
            print(result)
            game.end()
            game = CircleMinigame(rarities[index], screen.get_size())
            game.start()

        screen.fill((30, 144, 255))
        game.draw(screen, pygame.mouse.get_pos())
        pygame.display.flip()

    game.end()
    pygame.quit()