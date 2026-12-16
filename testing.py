#made by gemini, Will copy this for treasure chest (but i will make changes ofc)


import random
import pygame

pygame.init()

# Screen & Layout Constants
WIDTH, HEIGHT = 800, 400
CARD_W, CARD_H = 120, 120
GAP = 10
SLOT_SIZE = CARD_W + GAP
TOTAL_CARDS = 55
WIN_INDEX = 45  # The predetermined winning slot
SPIN_DURATION = 4500  # milliseconds

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Case Opening Prototype")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)

# Rarity definitions: (Name, Color, Weight)
RARITIES = [
    ("Common", (176, 195, 217), 60.0),
    ("Uncommon", (94, 152, 217), 20.0),
    ("Rare", (75, 105, 255), 10.5),
    ("Mythical", (136, 71, 255), 8.0),
    ("Legendary", (211, 44, 230), 0.999),
    ("Ancient", (235, 75, 75), 0.5),
    ("Secret", (255, 215, 0), 0.001),
]

names = [r[0] for r in RARITIES]
colors = {r[0]: r[1] for r in RARITIES}
weights = [r[2] for r in RARITIES]


def roll_item():
  return random.choices(names, weights=weights, k=1)[0]


def ease_out_cubic(t):
  return 1 - pow(1 - t, 3)


def start_spin():
  # 1. Fill the strip with visual filler items
  strip = [roll_item() for _ in range(TOTAL_CARDS)]

  # 2. Pre-determine the true winner and place it at WIN_INDEX
  winner = roll_item()
  strip[WIN_INDEX] = winner

  # 3. Calculate exact target X offset to align WIN_INDEX with screen center
  center_x = WIDTH // 2
  # Add slight randomness within the card width so it lands naturally
  jitter = random.randint(-CARD_W // 3, CARD_W // 3)
  target_x = (WIN_INDEX * SLOT_SIZE) + (CARD_W // 2) - center_x + jitter

  return strip, winner, target_x, pygame.time.get_ticks()


# Initial State
strip, winner, target_x, start_time = start_spin()
current_x = 0
spinning = True
won_item_text = ""

running = True
while running:
  for event in pygame.event.get():
    if event.type == pygame.QUIT:
      running = False
    elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
      if not spinning:
        strip, winner, target_x, start_time = start_spin()
        current_x = 0
        spinning = True
        won_item_text = ""

  # Update Animation
  if spinning:
    elapsed = pygame.time.get_ticks() - start_time
    progress = min(elapsed / SPIN_DURATION, 1.0)
    current_x = target_x * ease_out_cubic(progress)

    if progress >= 1.0:
      spinning = False
      won_item_text = f"You unboxed: {winner}! (Press SPACE to spin again)"

  # Draw Background & Case Window
  screen.fill((25, 27, 32))
  window_rect = pygame.Rect(50, HEIGHT // 2 - 75, WIDTH - 100, 150)
  pygame.draw.rect(screen, (15, 16, 20), window_rect)

  # Clip drawing so cards don't spill outside the case box
  screen.set_clip(window_rect)
  for i, item_name in enumerate(strip):
    card_x = (i * SLOT_SIZE) - current_x
    card_y = HEIGHT // 2 - (CARD_H // 2)

    # Only draw cards currently visible inside the window
    if -CARD_W < card_x < WIDTH:
      card_rect = pygame.Rect(card_x, card_y, CARD_W, CARD_H)
      pygame.draw.rect(screen, colors[item_name], card_rect, border_radius=6)

      label = font.render(item_name, True, (15, 15, 15))
      label_rect = label.get_rect(center=card_rect.center)
      screen.blit(label, label_rect)
  screen.set_clip(None)

  # Draw Center Needle Line
  pygame.draw.line(
      screen,
      (255, 50, 50),
      (WIDTH // 2, window_rect.top - 10),
      (WIDTH // 2, window_rect.bottom + 10),
      3,
  )

  # Draw Status Text
  if won_item_text:
    msg = font.render(won_item_text, True, (240, 240, 240))
    screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT - 50)))

  pygame.display.flip()
  clock.tick(60)

pygame.quit()
