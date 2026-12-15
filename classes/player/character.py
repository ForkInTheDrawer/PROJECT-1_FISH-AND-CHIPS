import pygame
import json
import os
from pathlib import Path

default_character = {
    "char_dimensions": (200, 200, 30, 50), # RECTANGLE DIMENSIONS + SIZE | (pos_X, pos_y, size_x, size_y)
    "char_speed": 200 # measured in pixels/second
    
}








class player:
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
        self.inventory = inventory_dict

    #----------------

    def save_inventory(self):
        save_folder = Path(os.getenv("LOCALAPPDATA")) / "Fish n Chips" / "saves"
        save_folder.mkdir(parents=True, exist_ok=True)

        inventory_path = save_folder / "inventory_storage.json"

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
            toolbar_slots[toolbar_index] = None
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
            "CONSUMABLE",
            "CONSUMABLES"
        }
        return str(item.get("category", "")).upper() in gear_categories

    def get_gear_storage_count(self):
        return sum(
            1 for item in self.inventory["plr_inv"]
            if self.is_gear_storage_item(item)
        )

    STACK_SIZE = 16

    def is_stackable_item(self, item):
        return str(item.get("category", "")).upper() in {"STONES", "SCRAP"}

    def get_stack_key(self, item):
        category = str(item.get("category", "")).upper()
        if category == "STONES":
            return (
                category,
                item.get("name"),
                item.get("rarity", "Honed"),
                item.get("locked", False)
            )
        if category == "SCRAP":
            return (
                category,
                item.get("name"),
                item.get("mutation"),
                item.get("locked", False)
            )
        return None

    def can_add_to_inventory(self, item):
        items = self.inventory["plr_inv"]

        if self.is_gear_storage_item(item):
            return self.get_gear_storage_count() < 20

        if not self.is_stackable_item(item):
            return self.get_regular_inventory_count() < self.get_max_slots()

        quantity = max(1, int(item.get("quantity", 1)))
        stack_key = self.get_stack_key(item)
        space_in_existing_stacks = sum(
            self.STACK_SIZE - int(existing.get("quantity", 1))
            for existing in items
            if self.is_stackable_item(existing)
            and self.get_stack_key(existing) == stack_key
            and int(existing.get("quantity", 1)) < self.STACK_SIZE
        )
        remaining = max(0, quantity - space_in_existing_stacks)
        new_slots_needed = (remaining + self.STACK_SIZE - 1) // self.STACK_SIZE
        return (
            self.get_regular_inventory_count() + new_slots_needed
            <= self.get_max_slots()
        )

    def get_regular_inventory_count(self):
        # Each dictionary in plr_inv represents one occupied slot.
        return sum(
            1 for item in self.inventory["plr_inv"]
            if not self.is_gear_storage_item(item)
        )

    def add_to_inventory(self, item):
        items = self.inventory["plr_inv"]

        if not self.can_add_to_inventory(item):
            return False

        item.setdefault("locked", False)

        # Stack stones and scrap when their identifying properties match.
        if self.is_stackable_item(item):
            remaining = max(1, int(item.get("quantity", 1)))
            stack_key = self.get_stack_key(item)

            for existing in items:
                if (
                    self.is_stackable_item(existing)
                    and self.get_stack_key(existing) == stack_key
                ):
                    current_quantity = int(existing.get("quantity", 1))
                    space = self.STACK_SIZE - current_quantity
                    if space > 0:
                        amount_to_add = min(space, remaining)
                        existing["quantity"] = current_quantity + amount_to_add
                        remaining -= amount_to_add
                    if remaining == 0:
                        return True

            while remaining > 0:
                new_stack = item.copy()
                amount_to_add = min(self.STACK_SIZE, remaining)
                new_stack["quantity"] = amount_to_add
                new_stack["slot_order"] = max(
                    (entry.get("slot_order", -1) for entry in items),
                    default=-1
                ) + 1
                items.append(new_stack)
                remaining -= amount_to_add
            return True

        # Non-stackable items keep their existing one-item-per-slot behavior.
        item["slot_order"] = max(
            (entry.get("slot_order", -1) for entry in items),
            default=-1
        ) + 1
        items.append(item)
        return True



        





# class obstacles:
#     def __init__(self, hitbox, shape)
