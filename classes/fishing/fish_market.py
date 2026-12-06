# Each Rarity has its own Multiplier. This file determines it
# Uses the Real time in ur pc lol

import json
import os
import random
import time
from pathlib import Path
from classes.fishing import fish_prices


MARKET_UPDATE_SECONDS = 180 #NOTE: Change this to change market time
MARKET_MIN = 0.6 # -40%
MARKET_MAX = 1.4 # +40%
MARKET_STEP = 0.15 #how far price can move in 1 update

class FishingMarket:
    reroll_cost = 20


    def __init__(self):
        self.multipliers = {}
        self.previous = {}
        self.next_update = 0

        local_app_data = os.getenv("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        save_folder = Path(local_app_data) / "Fish n Chips" / "saves"
        self.save_path = save_folder / "fish_market.json"

    def save_state(self):
        self.save_path.parent.mkdir(parents = True, exist_ok = True)

        with self.save_path.open("w", encoding = "utf-8") as file:
            json.dump(
                {
                    "next_update" : self.next_update,
                    "multipliers" : self.multipliers,
                    "previous" : self.previous
                },
                file,
                indent = 4
            )

    def load_state(self):
        #Starts once game starts

        now = time.time()

        if self.save_path.exists():
            try:
                with self.save_path.open(encoding = "utf-8") as file:
                    saved = json.load(file)
                self.multipliers = saved["multipliers"]
                self.previous = saved["previous"]
                self.next_update = float(saved["next_update"])
            except (OSError, ValueError, KeyError, TypeError):
                self.multipliers = {}
                self.previous = {}
                self.next_update = 0

        for rarity in fish_prices.RARITY_PRICE:
            self.multipliers.setdefault(rarity, 1.0)
            self.previous.setdefault(rarity, self.multipliers[rarity])

        if now >= self.next_update:
            self.shift_prices(now)

    def shift_prices(self, now = None):
        now = time.time() if now is None else now
        self.previous = dict(self.multipliers)

        for rarity in fish_prices.RARITY_PRICE:
            step = random.uniform(-MARKET_STEP, MARKET_STEP)
            new_value = self.multipliers.get(rarity, 1.0) + step
            self.multipliers[rarity] = round(
                max(MARKET_MIN, min(MARKET_MAX, new_value)),
                2
                )
        print(f"Market: {self.multipliers}") #NOTE: TEMP. REMOVE

        #Keeps doing the timer even if game is GONE!!!

        if self.next_update <= 0:
            self.next_update = now + MARKET_UPDATE_SECONDS
        while self.next_update <= now:
            self.next_update += MARKET_UPDATE_SECONDS

        self.save_state()

    def update(self):
        #Called every frame. Returns True on the frame the prices change
        if time.time() >= self.next_update:
            self.shift_prices()
            return True
        return False

    def reroll(self):
        self.next_update = 0
        self.shift_prices()
    
    def get_multiplier(self, rarity):
        return self.multipliers.get(rarity, 1.0)

    def get_seconds_left(self):
        return max(
            0,
            int(self.next_update - time.time())
        )

market = FishingMarket()