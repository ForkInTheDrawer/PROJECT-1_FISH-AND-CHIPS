import random
import pygame
import math
from . import fish_prices
from . import scrap_mutations
from .fish_sectors import FISH_SECTORS
from enum import Enum


from classes.animations import easing


class Item_Category(Enum):
    FISH = "FISH"
    SCRAP = "SCRAP"
    STONE = "STONES"


class Fishing: 
    def __init__(self, fish_data, scrap_data, stones_data): #Gets data ready
        self.fish_data = fish_data
        self.scrap_data = scrap_data
        self.stones_data = stones_data


        self.debug_mode = False #NOTE: DEBUG MODE

        self.is_fishing = False
        self.is_casting = False
    
        self.start_time = 0
        self.duration = 0
        self.cast_time_prompt = 0
        self.toss_start_time = 0
        self.bite_time = None
        self.bite_font = pygame.font.Font(None, 72)

        self.waiting_font = pygame.font.Font(None, 32)

        self.unlocked_sectors = ["Common", "Rare"]

        self.sector_weights = {
            "Common" : 80,
            "Rare" : 20
        }

    def choose_sector(self):
        available_sectors = self.unlocked_sectors

        sector_weights = [
            self.sector_weights[sector]
            for sector in available_sectors
        ]
        return random.choices(available_sectors, weights = sector_weights , k = 1)[0]

    def unlock_sector(self, sector_name, weight):
        pass #For fish sectors, TBA



    def choose_category(self): #Chooses category to get. 
        return random.choices(
            list(Item_Category),
            weights = [80,15,5],
            k = 1
    )[0]

    def choose_stone_rarity(self): #Chooses stone rarity
        stone_rarities = [
            "Honed",
            "Tidebound",
            "Soulbound",
            "Aetherbound"
        ]
        chances = [99.4, 0.5, 0.05, 0.05]
        return random.choices(stone_rarities, weights = chances, k = 1)[0]

    def choose_item_name(self, category, sector = None): #Checks for correct dictionary

        if category == Item_Category.FISH:
            sector = sector or self.choose_sector()
            names = FISH_SECTORS[sector]["fish"]
            item_weights = [
                self.fish_data[name].get("Weight", 1)
                for name in names
            ]
            return random.choices( names, weights = item_weights, k = 1)[0]
     

        elif category == Item_Category.SCRAP:
             return random.choice(list(self.scrap_data))

        else:
            return random.choice(list(self.stones_data))
        raise ValueError(f"Unknown item category!! {category}")

    def choose_scrap_mutation(self):
        mutations = [None, "Rusty", "Golden", "Prismatic", "Glitched"]
        weights = [59.9, 30, 8,2,0.1]

        return random.choices(mutations, weights = weights, k = 1)[0]

    def choose_fish(self, luck_multi = 1.0, mutation_bonus = 0.0): #Readys the fish to be caught

        category = self.choose_category()

        sector = None


        #----------SCRAP ----------
        if category == Item_Category.SCRAP:

            item_name = self.choose_item_name(category)
            mutation = self.choose_scrap_mutation()


            return {
                "name" : item_name,
                "category" : category.value,
                "price" : self.scrap_data[item_name]["PRICE"],
                "mutation" : mutation
            }

        #----------STONE ----------     
        elif category == Item_Category.STONE:
           item_name = self.choose_item_name(category)
           rarity = self.choose_stone_rarity()

           return {
            
                "name": item_name,
                "category": category.value,
                "rarity": rarity,
                "base_price": self.stones_data[item_name]["PRICE"],
                "weight": 1
           }

        #----------FISH----------
        sector = self.choose_sector()    
        name = self.choose_item_name(Item_Category.FISH, sector)
        details = self.fish_data[name]
        
        sector_rarities = FISH_SECTORS[sector]["rarities"]

        available_rarities = [
            rarity for rarity in details["Rarity"]
            if rarity in sector_rarities
        ]
        rarity_weights = {
            "Common": 64,
            "Rare": 22.5,
            "Epic": 10.5,
            "Legendary": 2.5,
            "Endangered": 0.4,
            "APEX": 0.099,
            "SECRET": 0.001
        }
        rarity_order = {
            "Common" : 0,
            "Rare" : 1,
            "Epic" : 2,
            "Legendary" : 3,
            "Endangered" : 4,
            "APEX" : 5,
            "SECRET" : 6
        }

        luck_adjusted_weights = [
            rarity_weights[rarity] * (
                luck_multi if rarity != "Common" else 1.0
            )
            for rarity in available_rarities
        ]


        fish_rarity = random.choices(
            available_rarities,
            weights = luck_adjusted_weights,
            k = 1
        )[0]
        


        #--------------------------MUTATIONS--------------

        if self.debug_mode:
            mutation_chances = [1.0, 1.0, 1.0]
        else:
            mutation_chances = [0.15, 0.15, 0.10]

        mutation_weights = {
            "Healthy": 30,
            "Meaty": 20,
            "Malnourished": 20,
            "tiny": 1,
            "GIANT": 1,
            "Radioactive": 0.2,
            "Void": 0.2,
            "Inky": 50,
            "Heavy": 40,
            "Burnt": 10,
            "Transparent": 2,
            "Gold": 15
        }

        #Mutation Bonus
        mutation_chances = [
            round(min(1.0, chance * (1 + mutation_bonus / 100)), 2)
            for chance in mutation_chances
        ]

        available_mutations = [
            mutation for mutation in details["Mutation"]
            if mutation in mutation_weights
        ]

        caught_mutations = []

        # First mutation roll
        if random.random() < mutation_chances[0] and available_mutations:
            mutation = random.choices(
                available_mutations,
                weights=[mutation_weights[m] for m in available_mutations],
                k=1
            )[0]
            caught_mutations.append(mutation)
            available_mutations.remove(mutation)

        # Second mutation roll
        if random.random() < mutation_chances[1] and available_mutations:
            mutation = random.choices(
                available_mutations,
                weights=[mutation_weights[m] for m in available_mutations],
                k=1
            )[0]
            caught_mutations.append(mutation)
            available_mutations.remove(mutation)

        # Third mutation roll
        if random.random() < mutation_chances[2] and available_mutations:
            mutation = random.choices(
                available_mutations,
                weights=[mutation_weights[m] for m in available_mutations],
                k=1
            )[0]
            caught_mutations.append(mutation)
            available_mutations.remove(mutation)

        

        #-------------------FISH RESULT-------------------

        caught_fish = {
            "name": name,
            "category" : category.value,
            "rarity": fish_rarity,
            "mutation": ", ".join(caught_mutations) if caught_mutations else "None",
            "weight": fish_prices.fish_weight_generation(fish_rarity)
        }


        for color in ("Color_1", "Color_2"):
            if color in details:
                caught_fish[color.upper()] = random.choice(details[color])

        return caught_fish


    def draw_bobber(self, screen, player_center, cast_target, camera_offset):
        #Arc

        if cast_target is None or not (self.is_casting or self.is_fishing):
            return

        cam_x, cam_y = camera_offset
        land_x = cast_target[0] - cam_x
        land_y = cast_target[1] - cam_y
        start_x, start_y = player_center

        #0 to 1 over 0.4 seconds

        elapsed = min(
            1.0,
            (pygame.time.get_ticks() - self.toss_start_time) / 400
        )

        arc_height = 60 * 4 * elapsed * (1 - elapsed)
        bob_x = start_x + (land_x - start_x) * elapsed
        bob_y = start_y + (land_y - start_y) * elapsed - arc_height

        if elapsed >= 1.0:
            bob_y += math.sin(pygame.time.get_ticks() / 250) * 4

        arc_points = []
        steps = 20

        for interval in range(steps + 1):
            progress = elapsed * interval / steps
            x = start_x + (land_x - start_x) * progress
            y = start_y + (land_y - start_y) * progress - 240 * progress * (1-progress)
            
            arc_points.append((round(x), round(y)))

        pygame.draw.lines(
            screen,
            (230,230,230),
            False,
            arc_points,
            2
        )
        pygame.draw.circle(
            screen, 
            (255, 80, 80), 
            (round(bob_x),
            round(bob_y)), 
            6
        )

        # "!" Signal

        if self.bite_time is not None:
            elapsed = max(
                0,
                (pygame.time.get_ticks() - self.bite_time) / 300
            )
            progress = min(elapsed, 1.0)

            eased = easing.ease_out_back(progress)
            scale = 0.35 + 0.65 * (eased + 2 * max(0, eased - 1))
            rise = 20 * easing.ease_out(progress)

            mark = self.bite_font.render("!", True, (255, 220, 60))
            scaled_size = (
                max(1, round(mark.get_width() * scale)),
                max(1, round(mark.get_height() * scale))
            )

            mark = pygame.transform.smoothscale(mark, scaled_size)
            mark_rect = mark.get_rect(
                midbottom = (
                    start_x,
                    start_y - 30 - round(rise)
                )
            )
            screen.blit(mark, mark_rect)



    def draw(self, screen):
        if not self.is_fishing or self.bite_time is not None:
            return

        pill_rect = pygame.Rect(
            0,0,
            500,100
        )
        pill_rect.center = (screen.get_width() // 2, 625)
        pygame.draw.rect(
            screen, 
            (30,30,30), 
            pill_rect,
            border_radius= 10
            )

        dots = "." * (pygame.time.get_ticks() // 400 % 4)
        text = self.waiting_font.render(
            "Waiting for fish" + dots,
            True,
            (255,255,255)
        )

        full_width = self.waiting_font.size("Waiting for fish...")[0]
        screen.blit(
            text,
            text.get_rect(
                midleft = (
                    pill_rect.centerx - full_width // 2,
                    pill_rect.centery
                    )
            )
        )

    def start(self): #Starts fishing
        if self.is_fishing or self.is_casting:
            return

        
        self.is_casting = True
        self.bite_time = None
        self.toss_start_time = pygame.time.get_ticks()
        self.cast_time_prompt = pygame.time.get_ticks() + 200
        
    def update(self):

        if not self.is_fishing and not self.is_casting:
            return False

        current_time = pygame.time.get_ticks()

        #Wait for 0.2 Seconds before printing casting (FOR ANIMATION)
        if self.is_casting is True and current_time >= self.cast_time_prompt:

            print("Casting Bait...")

            self.cast_time_prompt = current_time + 100 #NOTE: FIXED TIME BEFORE CAST (Original: 1500)
            self.is_casting = "waiting"


        #2.5 Seconds before fishing starts

        elif self.is_casting == "waiting" and current_time >= self.cast_time_prompt:

            self.is_casting = False
            self.is_fishing = True
            self.start_time = current_time
            if self.debug_mode:
                self.duration = 0
            else:
             self.duration = random.uniform(2,4) #NOTE: THIS IS THE RANDOM TIME. ADJUST FOR DEBUG (Original: 2,4)



            print('Fishing Started! Catch Time:',
                  round(self.duration , 1),
                  "seconds."
                  )

    


        #Check if fish is caught:

        elif self.is_fishing:
            elapsed_time = (current_time -self.start_time) / 1000

            if self.bite_time is None:
                if elapsed_time >= self.duration:
                    self.bite_time = current_time

            elif current_time - self.bite_time >= 800:
                self.bite_time = None
                self.is_fishing = False
                return True
            


        return False












