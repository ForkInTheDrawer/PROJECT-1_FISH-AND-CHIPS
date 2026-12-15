# basically the selling system

from classes.fishing import fish_prices
from classes.fishing import fish_market
from classes.fishing.scrap_mutations import SCRAP_MUTATIONS
from classes.ui_handling.sales.sell_confirmation import Sell_Confirmation


# FOR SELLING
def calculate_stone_price(stone, item_index):

    tier_multipliers = {
        "Honed" : 1.0,
        "Tidebound" : 2.5,
        "Soulbound" : 3.0,
        "Aetherbound" : 5.0
    }

    base_price = stone["base_price"]
    rarity = stone["rarity"]
    multiplier = tier_multipliers.get(rarity, 1.0)

    sale_price = base_price * multiplier

    return sale_price

#STONE
def cancel_sell_stone(player_data, item_index):
    items = player_data.inventory["plr_inv"]

    if not 0 <= item_index < len(items):
        return

    stone = items.pop(item_index)
    items.append(stone)

    player_data.save_inventory()

    print(f"Moved {stone['name']} to the back of inventory.")


def accept_sell_stone(player_data, item_index):
    items = player_data.inventory["plr_inv"]

    if not 0 <= item_index < len(items):
        return None

    stone = items[item_index]

    if stone.get("category") != "STONES":
        return None

    sale_price, currency = get_sale_value(player_data, stone)
    quantity = int(stone.get("quantity", 1))
    items.pop(item_index)

    player_data.chips += sale_price

    print(f"Chips: {player_data.chips:.2f}")
    player_data.save_inventory()

    return{
        "name" : stone["name"],
        "quantity" : quantity,
        "price" : sale_price,
        "currency" : "Chips"
    }

# GEARS (Sells for 50% of orig price)

GEAR_SELL_RATIO = 0.5

def calculate_gear_price(item):
    return round(item.get("price", 0) * GEAR_SELL_RATIO)

def is_sellable_gear(item):
    return str(item.get("category", "")).upper() != "FISHING ROD"

def sell_gear_item(player_data, item_index):
    items = player_data.inventory["plr_inv"]
    if not 0 <= item_index < len(items):
        return None

    item = items[item_index]

    if not player_data.is_gear_storage_item(item) or not is_sellable_gear(item):
        return None
    if item.get("locked", False):
        return None

    sale_price = calculate_gear_price(item)
    items.pop(item_index)

    player_data.cash += sale_price
    player_data.save_inventory()

    return {
        "name" : item["name"],
        "price" : sale_price,
        "currency" : "Coins"
    }

#Place for prices
def apply_selling_value(player_data, price):
    return price * (1 + player_data.get_total_stat("Selling Value") / 100)


def get_sale_value(player_data, item):
    category = str(item.get("category", "")).upper()

    if category == "STONES":
        price = calculate_stone_price(item, None)
        currency = "Chips"

    elif category == "SCRAP":
        mutation = item.get("mutation")

        if mutation == "Glitched":
            price = item["price"]
            currency = "Chips"
        else:
            mutation_data = SCRAP_MUTATIONS.get(mutation)
            multiplier = mutation_data["multiplier"] if mutation_data else 1.0
            price = item["price"] * multiplier
            currency = "Coins"

    elif category == "FISH":
        price = fish_prices.price_calculator(item)
        if price is not None:
            price *= fish_market.market.get_multiplier(item.get("rarity"))
        currency = "Coins"

    else:
        return None

    if price is None:
        return None

    unit_price = round(apply_selling_value(player_data, price))
    return unit_price * int(item.get("quantity", 1)), currency


#OTHER THINGS


#OTHER THINGS
def sell_regular_item(player_data, item, item_index):
    items = player_data.inventory["plr_inv"]
    if not 0 <= item_index < len(items):
        return None

    if items[item_index] is not item:
        return None

    sale = get_sale_value(player_data, item)
    if sale is None:
        return None
    sale_price, currency = sale
    quantity = int(item.get("quantity", 1))
    items.pop(item_index)

    if currency == "Chips":
        player_data.chips += sale_price
    else:
        player_data.cash += sale_price
    player_data.save_inventory()
    return{
        "name" : item["name"],
        "quantity" : quantity,
        "price" : sale_price,
        "currency" : currency
    }



def calculate_selected_sale_total(player_data, selected_indexes):
    items = player_data.inventory["plr_inv"]
    total_coins = 0
    total_chips = 0

    for index in sorted(set(selected_indexes), reverse = True):
        if not 0 <= index < len(items):
            continue

        item = items[index]

        if item.get("locked", False):
            continue

        if player_data.is_gear_storage_item(item):
            if is_sellable_gear(item):
                total_coins += calculate_gear_price(item)
            continue
        sale = get_sale_value(player_data, item)
        if sale is None:
            continue

        sale_price, currency = sale
        if currency == "Chips":
            total_chips += sale_price
        else:
            total_coins += sale_price
    return {
        "coins" : total_coins,
        "chips" : total_chips
    }

def sell_selected_items(player_data, selected_indexes):
    items = player_data.inventory["plr_inv"]

    total_coins = 0
    total_chips = 0
    sold_count = 0

    for index in sorted(set(selected_indexes), reverse = True):
        if not 0 <= index < len(items):
            continue

        item = items[index]

        if item.get("locked", False):
            continue
        if item.get("category") == "STONES":
            result = accept_sell_stone(player_data, index)
        elif player_data.is_gear_storage_item(item):
            result = sell_gear_item(player_data, index)
        else:
            result = sell_regular_item(player_data, item, index)

        if result is None:
            continue

        sold_count += int(result.get("quantity", 1))

        if result["currency"] == "Chips":
            total_chips += result["price"]
        else:
            total_coins += result["price"]
    return {
        "count" : sold_count,
        "coins" : total_coins,
        "chips" : total_chips
    }




def open_sell_confirmation(item):
    print("Rare Material Detected.")
    return Sell_Confirmation(item["name"])



def sell_all_unlocked(player_data):
    items = player_data.inventory["plr_inv"]

    total_coins = 0
    total_chips = 0
    sold_count = 0
    remaining_items = []

    for item in items:
        sale = None if item.get("locked", False) else get_sale_value(player_data, item)

        if sale is None:
            remaining_items.append(item)
            continue
        sale_price, currency = sale

        if currency == "Chips":
            total_chips += sale_price
        else:
            total_coins += sale_price

        sold_count += int(item.get("quantity", 1))

    if sold_count > 0:
        player_data.inventory["plr_inv"] = remaining_items
        player_data.cash += total_coins
        player_data.chips += total_chips
        player_data.save_inventory()
    
    return {
        "count" :sold_count,
        "coins" :total_coins,
        "chips" : total_chips
    }

        


def calculate_unlocked_val(player_data):
    items = player_data.inventory["plr_inv"]

    total_coins = 0
    total_chips = 0
    item_count = 0

    for item in items:
        if item.get("locked", False):
            continue

        sale = get_sale_value(player_data, item)
        if sale is None:
            continue

        sale_price, currency = sale

        if currency == "Chips":
            total_chips += sale_price
        else:
            total_coins += sale_price
        item_count += int(item.get("quantity", 1))

    return {
        "count" : item_count,
        "coins" : total_coins,
        "chips" : total_chips
    }