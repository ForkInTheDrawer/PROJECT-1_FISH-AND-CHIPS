import json
import random
import sys
import os
import time

from pathlib import Path



#Stock Rarity to be available

RARITY_STOCK_CHANCE = {
    "COMMON" : 80,
    "RARE" : 55,
    "EPIC" : 30,
    "LEGENDARY" : 10,
    "MYTHIC" : 2,
    "SPECIAL" : 0.2
}

def roll_in_stock(rarity):
    chance = RARITY_STOCK_CHANCE.get(str(rarity).upper(), 0)
    return random.uniform(0,100) < chance

CONSUMABLE_STOCK_RANGE = {
    "COMMON" : (2, 5),
    "RARE" : (1, 5),
    "EPIC": (1, 3),
    "LEGENDARY" : (1, 1) 
}

def roll_consumable_stock(rarity):
    low, high = CONSUMABLE_STOCK_RANGE.get(
        str(rarity).upper(), (1,1)
    )
    return random.randint(low, high)



class ShopStock:
    def __init__(self):

        if getattr(sys, "frozen", False):
            project_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        else:
            project_root = Path(__file__).resolve().parents[3]

        gear_path = project_root / "data" / "gear_items.json"

        with gear_path.open(encoding = "utf-8") as file:
            self.item_data = json.load(file)

        self.gear_templates = self.item_data["GEAR"]
        self.consumable_templates = self.item_data["CONSUMABLES"]

        #SHOP ROTATION (rotates every 2 mins)
            #NOTE: CHANGE THIS TO CHANGE TIMER COUNT.
        self.restock_seconds = 120
        self.reroll_cost = 10
        self.stock = []
        self.next_restock = 0

        local_app_data = os.getenv("LOCALAPPDATA")
        if local_app_data:
            save_folder = Path(local_app_data) / "Fish n Chips" / "saves"
        else:
            save_folder = Path.home() / "AppData" / "Local" / "Fish n Chips" / "saves"

        save_folder.mkdir(parents=True, exist_ok=True)
        self.save_path = save_folder / "shop_stock.json"


    def generate_gear(self, category, item_name):
        category = category.upper()

        template = self.gear_templates[category][item_name]

        rolled_stats = {}

        for stat_name, stat_data in template.get("Stats", {}).items():

            if isinstance(stat_data, dict) and stat_data.get("Randomized"):

                value = random.uniform(
                    stat_data["Min"],
                    stat_data["Max"]
                )

                rolled_stats[stat_name] = round(value, 2)

            else:
                rolled_stats[stat_name] = stat_data

        return {
            "name": item_name,
            "category": category,
            "rarity": template.get("Rarity", "Common"),
            "description": template.get("Description", ""),
            "stats": rolled_stats,
            "price": template.get("Price", 0),
            "quantity": 1,
            "stock_left" : 1
        }

    def generate_consumable(self, item_name):
        template = self.consumable_templates[item_name]

        return {
            "name" : item_name,
            "category": "CONSUMABLES",
            "rarity": template.get("Rarity", "Common"),
            "description": template.get("Description", ""),
            "stats": dict(template.get("Stats", {})),
            "amount": template.get("Amount", 1),
            "duration" : template.get("Duration", 0),
            "price": template.get("Price", 0),
            "quantity": 1,
            "stock_left" : roll_consumable_stock(template.get("Rarity", "Common"))
            }

    def generate_stock(self):
        stock = []

        #Generate all gear Items.

        for category, items in self.gear_templates.items():
            for item_name in items:
                gear = self.generate_gear(category, item_name)
                stock.append(gear)

        #Generate all CONSUMABLE items:

        for item_name in self.consumable_templates:
            consumable = self.generate_consumable(item_name)
            stock.append(consumable)

        for item_name, template in self.item_data.get("PLACEABLES", {}).items():
            stock.append({
                "name": item_name,
                "category" : "PLACEABLE",
                "rarity" : template.get("Rarity", "Common"),
                "description" : template.get("Description", ""),
                "stats" : {},
                "price" : template.get("Price", 0),
                "quantity" : 1
            })


        for item in stock:
            item["in_stock"] = roll_in_stock(item["rarity"])
        return stock


    #SHOP ROTATION

    def save_state(self):
        with self.save_path.open("w", encoding = "utf-8") as file:
            json.dump(
                {
                    "next_restock" : self.next_restock,
                    "stock" : self.stock
                },
                file,
                indent = 4
            )

    def load_state(self):
        now = time.time()

        if self.save_path.exists():
            try:
                with self.save_path.open(encoding = "utf-8") as file:
                    saved = json.load(file)
                self.stock = saved["stock"]
                self.next_restock = float(saved["next_restock"])
            except (OSError, ValueError, KeyError, TypeError):
                self.stock = []
                self.next_restock = 0
        if not self.stock or now >= self.next_restock:
            self.restock(now)


    def restock(self, now = None):
        now = time.time() if now is None else now
        self.stock = self.generate_stock()

        #2 min still runs
        if self.next_restock <= 0:
            self.next_restock = now + self.restock_seconds
        while self.next_restock <= now:
            self.next_restock += self.restock_seconds
        self.save_state()

    def update(self):
        #Updates once shop restocks
        if time.time() >= self.next_restock:
            self.restock()
            return True
        return False

    def get_seconds_left(self):
        return max(0, int(self.next_restock - time.time()))

    def reroll(self):
        self.next_restock = time.time() + self.restock_seconds
        self.stock = self.generate_stock()
        self.save_state()