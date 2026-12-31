import pygame
import json
import os
from pathlib import Path

default_character = {
    "char_dimensions": (200, 200, 30, 50), # RECTANGLE DIMENSIONS + SIZE | (pos_X, pos_y, size_x, size_y)
    "char_speed": 200 # measured in pixels/second
    
}








class player:
    STACK_LIMIT = 16 #TBA
    def __init__(
                self, 
                 name_val="john", 
                 gender_val="M", 
                 cash_val=0, 
                 chips_val=500, 
                 luck_val=0, 
                 walkspeed=default_character["char_speed"],
                 dimensions=default_character["char_dimensions"]
                 ):

        
        self.character= pygame.Rect(dimensions)
        self.name = name_val
        self.gender = gender_val
        self.cash = cash_val
        self.chips = chips_val
        self.luckMult = luck_val
        self.walkspeed = walkspeed
        
        self.inventory = {}        

    #----------------
        #NOTE: DO THESE LATER ONCE YOU UNDERSTAND HOW TO IMPLEMENT THEM:
        # self.gender = gender
        # self.cash = cash
        # self.chips = chips
        # self.luck = luck

    #NOTE: "STARTING HERE, IT PULLS inventory_storage.json" 
        save_folder = Path(os.getenv("LOCALAPPDATA")) / "Fish n Chips" / "saves"
        save_folder.mkdir(parents=True, exist_ok=True)

        inventory_path = save_folder / "inventory_storage.json"

        if inventory_path.exists():
            with inventory_path.open(encoding="utf-8") as file:
                inventory_dict = json.load(file)
        else:
            inventory_dict = {
                "maximum_slots": 10,
                "plr_inv": []
            }

            with inventory_path.open("w", encoding="utf-8") as file:
                json.dump(inventory_dict, file, indent=4)

        inventory_dict.setdefault("equipped_gear", {
            "Head" : None,
            "Body" : None,
            "Ring" : None,
            "Boots": None        
            })

        #Older items before new update That doesnt have a backpack slot yet

        inventory_dict["equipped_gear"].setdefault("Backpack", None)

        inventory_dict.setdefault("toolbar_slots", [
            {
                "name" : "Starter Rod",
                "category" : "FISHING ROD",
                "description" : "I woke up with this in my hand.",
                "stats" : {},
                "quantity" : 1
            },
            None,
            None,
            None,
            None
        ])
        inventory_dict.setdefault("active_effects", [])

        for position, item in enumerate(inventory_dict["plr_inv"]):
            item.setdefault("slot_order", position)
            if str(item.get("category", "")).upper() in {"CONSUMABLE", "CONSUMABLES"}:
                item.setdefault("max_amount", int(item.get("amount", 1)))
        # Currencies

        self.cash = inventory_dict.setdefault("cash", cash_val)
        self.chips = inventory_dict.setdefault("chips", chips_val)
        self.inventory = inventory_dict

    #----------------

    def save_inventory(self):
        save_folder = Path(os.getenv("LOCALAPPDATA")) / "Fish n Chips" / "saves"
        save_folder.mkdir(parents=True, exist_ok=True)

        inventory_path = save_folder / "inventory_storage.json"

        self.inventory["cash"] = self.cash
        self.inventory["chips"] = self.chips
        
        with inventory_path.open("w", encoding="utf-8") as file:
            json.dump(self.inventory, file, indent=4)

    def use_consumable(self, toolbar_index):
        toolbar_slots = self.inventory["toolbar_slots"]
        if not 1<= toolbar_index <=4:
            return False
        item = toolbar_slots[toolbar_index]
        if item is None:
            return False
        if str(item.get("category", "")).upper() not in {
            "CONSUMABLE","CONSUMABLES"
        }:
            return False
        amount = int(item.get("amount", 1))
        duration = float(item.get("duration", 0))
        if amount <= 0 or duration <= 0:
            return False
        active_effects = self.inventory.setdefault("active_effects", [])
        for stat_name, stat_value in item.get("stats", {}).items():
            existing_effect = next(
                (
                effect for effect in active_effects
                if effect.get("source") == item.get("name")
                and effect.get("stat") == stat_name
                ),
                None
            )
            if existing_effect is not None:
                existing_effect["remaining"] += duration
            else:
                active_effects.append({
                    "source" : item.get("name"),
                    "stat" : stat_name,
                    "value" : stat_value,
                    "remaining" : duration
                })

        item["amount"] -= 1
        if item["amount"] <= 0:
            item["quantity"] = int(item.get("quantity", 1)) - 1
            if item["quantity"] <= 0:
                toolbar_slots[toolbar_index] = None
            else:
                item["amount"] = int(item.get("max_amount", amount))
        self.save_inventory()
        return True


    def update_active_effects(self, dt):
        active_effects = self.inventory.setdefault("active_effects", [])
        for effect in active_effects:
            effect["remaining"] = max(
                0,
                round(float(effect.get("remaining", 0)) - dt, 2)
                )
        self.inventory["active_effects"] = [
            effect for effect in active_effects
            if effect["remaining"] > 0
        ]

    def get_total_stat(self, stat_name):
        total = 0.0

        for item in self.inventory["equipped_gear"].values():
            if item is None:
                continue
            value = item.get("stats", {}).get(stat_name, 0)
            if isinstance(value, (int, float)):
                total += value
        for effect in self.inventory.get("active_effects", []):
            if effect.get("stat") == stat_name:
                value = effect.get("value", 0)
                if isinstance(value, (int, float)):
                    total += value
        return total

    def get_slot_increase(self, item):
        if item is None:
            return 0
        try:
            return float(str(item.get("stats", {}).get("Slot Increase", 0)))
        except ValueError:
            return 0

    def valid_change_equipment(self, slot_name, replacement = None):
        old_item = self.inventory["equipped_gear"].get(slot_name)
        lost_slots = (
            self.get_slot_increase(old_item)
            - self.get_slot_increase(replacement)
        )
        if lost_slots <= 0:
            return True

        return(
            self.get_regular_inventory_count()
            <= self.get_max_slots() - int(lost_slots)
        )

    def record_catches(self, item):
        if item.get("category") != "FISH":
            return

        index = self.inventory.setdefault("fish_index", {})
        index[item["name"]] = index.get(item["name"], 0) + 1

    def get_max_slots(self):
        bonus = 0

        for item in self.inventory["equipped_gear"].values():
            if item is None:
                continue
            try:
                bonus += float(str(item.get("stats", {}).get("Slot Increase", 0)))
            except ValueError:
                pass
        return int(self.inventory["maximum_slots"] + bonus)

    def is_gear_storage_item(self, item):
        gear_categories = {
            "HEAD",
            "BODY",
            "RING",
            "BOOTS",
            "GEAR",
            "FISHING ROD",
            "BACKPACK",
            "PLACEABLE",
            "CONSUMABLE",
            "CONSUMABLES"
        }
        return str(item.get("category", "")).upper() in gear_categories

    def get_gear_storage_count(self):
        return sum(
            1 for item in self.inventory["plr_inv"]
            if self.is_gear_storage_item(item)
        )

    def get_regular_inventory_count(self):
        return sum(
            1 for item in self.inventory["plr_inv"]
            if not self.is_gear_storage_item(item)
        )


    def stack_key(self, item):
        category = str(item.get("category", "")).upper()
        if category == "STONES":
            return ("STONES", item.get("name"), item.get("rarity"))
        if category == "SCRAP":
            return ("SCRAP", item.get("name"), item.get("mutation"))
        if category in {"CONSUMABLE", "CONSUMABLES"}:
            return (
                "CONSUMABLES",
                item.get("name"),
                int(item.get("max_amount", item.get("amount", 1))),
            )
        return None


    def find_stack_target(self, item):
        key = self.stack_key(item)
        if key is None or item.get("locked", False):
            return None
        for existing in self.inventory["plr_inv"]:
            if(
                self.stack_key(existing) == key
                and not existing.get("locked", False)
                and int(existing.get("quantity", 1)) < self.STACK_LIMIT
            ):
                return existing
        return None

    def add_to_inventory(self, item):
        items = self.inventory["plr_inv"]
        quantity = int(item.get("quantity", 1))
        if str(item.get("category", "")).upper() in {"CONSUMABLE", "CONSUMABLES"}:
            item.setdefault("max_amount", int(item.get("amount", 1)))

        target = self.find_stack_target(item)
        room = 0
        if target is not None:
            room = self.STACK_LIMIT - int(target.get("quantity", 1))
        leftover = max(0, quantity - room)
        print("STACK DEBUG:", self.stack_key(item), "| limit:", self.STACK_LIMIT, "| target qty:", None if target is None else target.get("quantity", 1))

        if leftover > 0:
            if self.is_gear_storage_item(item):
                if self.get_gear_storage_count() >= 20:
                    return False
            elif self.get_regular_inventory_count() >= self.get_max_slots():
                return False

        if target is not None:
            target["quantity"] = int(target.get("quantity", 1)) + min(room, quantity)
        if leftover == 0:
            return True

        item["quantity"] = leftover
        item.setdefault("locked", False)
        item["slot_order"] = max(
            (i.get("slot_order", -1) for i in items), default = -1
        ) + 1
        items.append(item)
        return True



        





# class obstacles:
#     def __init__(self, hitbox, shape)
