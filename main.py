"GAME NAME: Fish n Chips"
#Hi this is the game
import pygame
import json
import os
import subprocess
import math
import sys



#Imports from other files   

from function import collisions

from classes.ui_handling import gui

from classes.player import character

from classes.fishing import fishing
from classes.fishing.casting_minigame import CastingMinigame
from classes.fishing import fish_market

from classes.ui_handling import inventory_sorting


from classes.ui_handling.fishing_ui.inventory_full import InventoryFull
from classes.ui_handling.fishing_ui.inventory_window import InventoryWindow
from classes.ui_handling.fishing_ui.fish_popup import FishPopUp
from classes.ui_handling.fishing_ui.user_toolbar import Toolbar

from classes.ui_handling.fishing_ui.gear_highlight import GearHighlight

from classes.ui_handling.sales.shop_window import ShopWindow
from classes.ui_handling.sales.sell_notif import Sell_Notification
from classes.ui_handling.sales.sell_menu import SellMenu
from classes.ui_handling.sales.market_panel import MarketPanel
from classes.ui_handling.sales.sell_confirmation import Sell_Confirmation
from classes.ui_handling.sales.shop_stock import ShopStock

from classes.world.world_map import WorldMap, CELL

from events import keyboard_events
from events import mouse_events
from events import selling_events
from events import fast_move

from pathlib import Path

def resource_path(relative_path):
    meipass = getattr(sys, '_MEIPASS', None)
    if meipass:
        base_path = Path(meipass)
    else:
        base_path = Path(__file__).resolve().parent

    return base_path / relative_path




#NOTE: JSON THING
from pathlib import Path



#Screen Dimensions + update version Number when you release a new version
WIDTH = 1200
HEIGHT = 800
GAME_VERSION = "1.0.9 ALPHA"


FPS = 60
clock = pygame.time.Clock()


def format_short(value):
    value = float(value)
    sign = "-" if value < 0 else ""
    value = abs(value)
    for limit, suffix in (
        (1_000_000_000_000, "T"),
        (1_000_000_000, "B"),
        (1_000_000, "M"),
        (1_000, "K"),
    ):
        if value >= limit:
            return sign + f"{value / limit:.1f}".removesuffix(".0") + suffix
    return f"{sign}{value:,.0f}"



def launch_editor_demo(current_process):
    if current_process is not None and current_process.poll() is None:
        return current_process

    env = os.environ.copy()
    if getattr(sys, "frozen", False):
        command = [sys.executable, "--editor-demo"]
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1" #editor extracts its own copy
    else:
        command = [sys.executable, str(Path(__file__).resolve()), "--editor-demo"]
    try:
        return subprocess.Popen(command, env=env)
    except OSError as error:
        print(f"Error: {error}")
        return current_process

#BELOW THIS IS LOCAL TO main()
def main():
    pygame.init()

    #Initializing stuff lol

    fish_popup = None
    fishing_prompt_delay_start = None #TRACKS WHEN POPUP APPEAR
    shop_open = False
    sell_confirmation = False
    sell_item_index = None
    inventory_open = False
    
    dragging_inventory_index = None
    dragging_toolbar_index = None
    dragging_equipment_slot = None
    manual_sell_mode = False
    manual_sell_selected = set()
    shop_prompt_was_visible = False
    sell_menu_open = False
    sell_confirmation_action = None
    pending_purchase = None


    fish_path = resource_path("data/fishies.json")
    with fish_path.open(encoding="utf-8") as file:
        item_dictionary = json.load(file)

    #DICTIONARIES:

    fish_dictionary = item_dictionary["FISH"]
    scrap_dictionary = item_dictionary["SCRAP"]
    stones_dictionary = item_dictionary["STONES"]

    fishing_system = fishing.Fishing(
        fish_dictionary ,
        scrap_dictionary,
        stones_dictionary
    )

    casting_minigame = None
    casting_result = 1.0

    #NOTE: Windows + Game version
    screen = pygame.display.set_mode((WIDTH, HEIGHT))




    pygame.display.set_caption(f"Fish N' Chips V{GAME_VERSION}") #DISPLAY

    #HUD FONTS:
    
    hud_font = pygame.font.SysFont("consolas", 20, bold=True)
    hud_small_font = pygame.font.SysFont("consolas",16)
    hud_title_font = pygame.font.SysFont("consolas", 26, bold=True)



    #NOTE: it makes the game run at a constant speed, regardless of the computer's performance
  
    MENU_BACKGROUND_COLOR = (30,144,255)


    game_running = True


    
 #-----------------------------------
    #NOTE: CHARACTER INFORMATION:
    
    player_data = character.player(name_val="John Fisher", gender_val="",cash_val=0, luck_val=0, walkspeed=200)
    player = player_data.character
    player_speed = player_data.walkspeed
    player_pos = pygame.Vector2(player.topleft)

    debug_mode = False

    #EASTER EGG: press "." 10 times.
    period_presses = 0
    last_period_time = 0
    editor_process = None

    #NOTE: ISLAND INFORMATION: (Will delete later)
    island_size = (800, 900)

    island_pos = pygame.Vector2(
        (WIDTH - island_size[0]) / 2,
        (HEIGHT - island_size[1]) / 2
        )
    
    fish_island = pygame.Rect(
        island_pos, 
        island_size
        ) 

        #NOTE: ISLAND TERRAIN:

    #NOTE: ROCK FORMATION + LOCATION:
    gray_stone = pygame.Rect(
        fish_island.left + 70,
        fish_island.bottom - 150,
        100 ,
        80
    )

    #NOTE: Store Info + Location + Proximity:
            # vendor store is where you Sell
    vendor_store = pygame.Rect(
        fish_island.centerx - 100, 
        fish_island.top + 20,
        180 ,
        100
    )
    vendor_proximity = vendor_store.inflate(10, 50)

            #Fishing supplies Shop is where you Buy
    
    fishing_shop = pygame.Rect(
        fish_island.left  + 30 ,
        fish_island.top + 200 ,
        100 ,
        180
    )
    fishing_shop_proximity = fishing_shop.inflate(130,40)




    #NOTE: Dock Location + Size 
    dock = pygame.Rect(
        fish_island.right ,
        fish_island.top + 100 ,
        400,
        150
    )

    #NOTE: Interact Detector:


        #FISHING STATE:



    #NOTE: Prompt information:

    fishing_prompt = gui.GUI.proximity_prompt("fish!", key=pygame.K_e)
    fishing_prompt.label = "Click on the water to fish!"
    fishing_prompt_was_visible =  False
    sell_prompt = gui.GUI.proximity_prompt("sell!" , key=pygame.K_q)
    sell_prompt_was_visible = False
    shop_prompt = gui.GUI.proximity_prompt("open shop!" , key=pygame.K_f)


    #Custom classes DUmp
    inventory_full_prompt = InventoryFull()
    sell_notifications = Sell_Notification()
    inventory_window = InventoryWindow()
    toolbar = Toolbar()
    shop_stock = ShopStock()
    shop_stock.load_state()
    fish_market.market.load_state()
    shop_window = ShopWindow(shop_stock.stock)
    sell_menu = SellMenu()
    market_panel = MarketPanel()
    gear_highlight = GearHighlight()
    quick_transfer = fast_move.QuickTransferManager()
#--------------------------------------------
    quick_transfer.register(
        "inventory",
        fast_move.InventoryArea(player_data),
        ["equipment", "toolbar"]
    )
    quick_transfer.register(
        "toolbar",
        fast_move.ToolbarArea(player_data, toolbar),
        ["inventory"]
    )

    quick_transfer.register(
        "equipment",
        fast_move.EquipmentArea(player_data),
        ["inventory"]
    )

#-------------------------------------------#

    #NOTE: Map from Editor.
    world = WorldMap(resource_path("projects/MyIsland.fnc"), island="island_4")
    # world = WorldMap(resource_path("projects/MyIsland.fnc"))
    # world = WorldMap(resource_path("projects/MyIsland.fnc"), island="island_1")



    dock = world.zone_group("dock")
    vendor_proximity = world.zone_group("vendor")
    fishing_shop_proximity = world.zone_group("shop")

    world_bounds = pygame.Rect(
        0,0,
        world.width,
        world.height
    )
    walkable_area = [world_bounds, world_bounds]
    obstacles = [
        pygame.Rect(
            col * CELL,
            row * CELL,
            CELL, CELL
        )
        for col, row in world.collission
        ]



   #NOTE: CAMERA INFORMATION:
    spawn_pixel = world.spawn_pixel()
    player.center = spawn_pixel if spawn_pixel is not None else world_bounds.center
    player_pos = pygame.Vector2(player.topleft)

    player_world_rect = pygame.Rect(
        round(player_pos.x),
        round(player_pos.y),
        player.width,
        player.height,

    )

        #NOTE: MOVEMENT + COLLISION:
    if not collisions.is_walkable(
        (player_pos.x, player_pos.y),
        player,
        walkable_area ,
        obstacles
        ):
        player_pos.update(fish_island.topleft)
        player.center = fish_island.center

    #NOTE: CASTING SYSTEM
    cast_target = None
    toss_start_time = 0
    ROD_LINE_LENGTH = 400
    last_line_warning = -10000 #Equals to 10 seconds
    camera_offset_x = 0
    camera_offset_y = 0

    def line_warning():
        nonlocal last_line_warning
        now = pygame.time.get_ticks()
        if now - last_line_warning >= 10000:
            last_line_warning = now
            sell_notifications.add_notif(
                message = "This line can't go that far...",
                border_color = (255, 70, 70),
                shake = True
            )

    def try_start_casting(target = None):
        nonlocal casting_minigame, cast_target

        if target is not None:
            dx = target[0] - player_world_rect.centerx
            dy = target[1] - player_world_rect.centery
            if (dx * dx + dy * dy) ** 0.5 > ROD_LINE_LENGTH:
                line_warning()
                return

        if (
            fish_popup is not None
            or fishing_system.is_casting
            or fishing_system.is_fishing
        ):
            return
        if not (
            dock.colliderect(player_world_rect)
            or world.is_near_water(player_world_rect)
            ):
            sell_notifications.add_notif(
                message = "Stand on the dock or near water to Fish!",
                border_color = (255, 70, 70),
                shake = True
            )
            return

        toolbar_slots = player_data.inventory["toolbar_slots"]
        inventory_items = player_data.inventory["plr_inv"]

        rod_in_inv = any(
            str(item.get("category", "")).upper() == "FISHING ROD"
            for item in inventory_items
        )
        rod_in_toolbar = any(
            item is not None
            and str(item.get("category", "")).upper() == "FISHING ROD"
            for item in toolbar_slots
        )
        has_rod = rod_in_inv or rod_in_toolbar

        rod_equipped = (
            toolbar_slots[0] is not None
            and str(toolbar_slots[0].get("category", "")).upper() == "FISHING ROD"
            and toolbar.selected_slot == 0
        )

        if not has_rod or not rod_equipped:
            sell_notifications.add_notif(
                message = "Equip a Rod to fish!",
                border_color = (255, 70, 70),
                shake = True
            )
        elif (
            player_data.get_regular_inventory_count() < player_data.get_max_slots()
        ):
            casting_minigame = CastingMinigame(WIDTH, HEIGHT)
            cast_target = target
            print(f"Cast target: {cast_target}")



#-----------------------------------
    #NOTE: Main Game Loop
    while game_running:
        dt = clock.tick(FPS) / 1000
        sell_notifications.update(dt)
        player_data.update_active_effects(dt)
        if shop_stock.update():
            shop_window.set_stock(shop_stock.stock)
        
        fish_market.market.update()

        if casting_minigame is not None:
            casting_minigame.update(dt)


        #NOTE: Event Handling System

        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_PERIOD:
                    now = pygame.time.get_ticks()

                    if now - last_period_time > 2000:
                        period_presses = 0

                    last_period_time = now
                    period_presses += 1

                    if period_presses >= 10:
                        period_presses = 0
                        already_open = (
                            editor_process is not None
                            and editor_process.poll() is None
                        )
                        editor_process = launch_editor_demo(editor_process)

                        if not already_open:
                            sell_notifications.add_notif(
                                message="Opening (Demo) Map Editor...",
                                border_color=(255, 255, 102)
                            )


            #NOTE: When Game is quitted

            if event.type == pygame.QUIT:
                game_running = False

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                if not manual_sell_mode:
                    inventory_open = not inventory_open

            elif inventory_open and event.type == pygame.MOUSEWHEEL:
                inventory_window.handle_event(event)
                
            elif (
                inventory_open and event.type == pygame.MOUSEBUTTONUP and event.button == 1
            ):
            #DRAGGING EQUIPMENT SLOT:
                if dragging_equipment_slot is not None:
                    window_rect = pygame.Rect(
                        0,0,
                        inventory_window.width,
                        inventory_window.height
                    )
                    window_rect.center = screen.get_rect().center
                    target_slot = inventory_window.gear_window.get_slot_index_at_pos(
                        event.pos,
                        window_rect
                    )
                    if (
                        target_slot is not None
                        and not player_data.valid_change_equipment(dragging_equipment_slot)
                    ):
                        sell_notifications.add_notif(
                            message = "Free Up Backpack Slots First!",
                            border_color = (255, 70, 70),
                            shake = True
                        )
                    else:
                        inventory_window.gear_window.unequip_item(
                            player_data,
                            dragging_equipment_slot,
                            target_slot
                        )
                    dragging_equipment_slot = None



                # DRAGGING FROM TOOLBAR INTO GEAR INVENTORY
                elif dragging_toolbar_index is not None:
                    toolbar_target_index = toolbar.get_slot_index_at_pos(event.pos)
                    toolbar_slots = player_data.inventory["toolbar_slots"]

                    #HOTBAR -> HOTBAR (swap)
                    if (
                        toolbar_target_index is not None
                        and toolbar_target_index != dragging_toolbar_index
                    ):
                        moving_item = toolbar_slots[dragging_toolbar_index]
                        target_item = toolbar_slots[toolbar_target_index]

                        if (
                            toolbar.can_place_in_slot(moving_item, toolbar_target_index)
                            and toolbar.can_place_in_slot(target_item, dragging_toolbar_index)
                        ):
                            toolbar_slots[dragging_toolbar_index] = target_item
                            toolbar_slots[toolbar_target_index] = moving_item
                            player_data.save_inventory()

                    elif inventory_window.active_tab == "Gear":
                        window_rect = pygame.Rect(
                            0, 0,
                            inventory_window.width,
                            inventory_window.height
                        )
                        window_rect.center = screen.get_rect().center
                        target_index = inventory_window.gear_window.get_slot_index_at_pos(
                            event.pos, window_rect
                        )
                        toolbar_slots = player_data.inventory["toolbar_slots"]
                        item = toolbar_slots[dragging_toolbar_index]
                        if (
                            target_index is not None
                            and item is not None
                            ):
                            item["gear_slot"] = target_index
                            added = player_data.add_to_inventory(item)
                            if added is not False:
                                toolbar_slots[dragging_toolbar_index] = None
                                player_data.save_inventory()
                    dragging_toolbar_index = None

                # DRAGGING FROM GEAR INVENTORY
                elif dragging_inventory_index is not None:
                    items = player_data.inventory["plr_inv"]
                    if inventory_window.active_tab == "Gear":
                        toolbar_target_index = toolbar.get_slot_index_at_pos(event.pos)

                        # MOVE ROD INTO TOOLBAR SLOT 1
                        if (
                            toolbar_target_index is not None
                            and 0 <= dragging_inventory_index < len(items)
                        ):
                            item = items[dragging_inventory_index]
                            toolbar_slots = player_data.inventory["toolbar_slots"]
                            category = str(item.get("category", "")).upper()

                            if toolbar_target_index == 0:
                                #SLOT 1 (fishing rod only)
                                if (
                                    category == "FISHING ROD"
                                    and toolbar_slots[0] is None
                                    ):
                                    toolbar_slots[0] = items.pop(dragging_inventory_index)
                                    player_data.save_inventory()
                            elif 1 <= toolbar_target_index <= 4:
                                #SLOTS 2-5(gears and consumables)
                                allowed_categories = {
                                    "HEAD",
                                    "BODY",
                                    "RING",
                                    "BOOTS",
                                    "GEAR",
                                    "CONSUMABLE",
                                    "CONSUMABLES"
                                }

                                if (
                                    category in allowed_categories
                                    and toolbar_slots[toolbar_target_index] is None
                                ):
                                    toolbar_slots[toolbar_target_index] = items.pop(
                                        dragging_inventory_index
                                    )
                                    player_data.save_inventory()


                
                        #EQUIP GEARS
                        
                        elif toolbar_target_index is None:
                            window_rect = pygame.Rect(
                                0,0,
                                inventory_window.width,
                                inventory_window.height
                            )
                            window_rect.center = screen.get_rect().center
                            equipment_slot = inventory_window.gear_window.get_equipment_slot_at_pos(
                                event.pos,
                                window_rect
                            )
                            #EQUIP ITEM
                            if equipment_slot is not None:
                                inventory_window.gear_window.equip_item(
                                    player_data,
                                    dragging_inventory_index,
                                    equipment_slot
                                )
                            #RE ARRANGE ITEMS INSIDE GEAR GRID
                            else:
                                target_slot = inventory_window.gear_window.get_slot_index_at_pos(
                                    event.pos,
                                    window_rect
                                )
                                changed = inventory_window.gear_window.rearrange_items(
                                    player_data.inventory,
                                    dragging_inventory_index,
                                    target_slot
                                )
                                if changed:
                                    player_data.save_inventory()


                    # REGULAR INVENTORY DRAGGING
                    else:
                        target_index = inventory_window.get_slot_index_at_position(
                            event.pos, screen
                        )

                        if (
                            target_index is not None
                            and target_index < len(items)
                            and target_index != dragging_inventory_index
                        ):
                            if inventory_sorting.swap_inventory_items(
                                items,
                                dragging_inventory_index,
                                target_index,
                                swap_default_order=(
                                    inventory_window.sort_dropdown.selected_option == "Default"
                                )
                            ):
                                player_data.save_inventory()

                    dragging_inventory_index = None



            elif inventory_open and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if inventory_window.handle_event(event) is not None:
                    continue
                if manual_sell_mode:
                    #CANCEL BUTTON FOR MANUAL SELLING
                    if inventory_window.manual_cancel_button_rect.collidepoint(event.pos):
                        inventory_open = False
                        manual_sell_mode = False
                        manual_sell_selected.clear()
                        dragging_inventory_index = None
                        continue
                    #SELL BUTTON FOR MANUAL SELLING

                    if inventory_window.manual_sell_button_rect.collidepoint(event.pos):
                        if manual_sell_selected:
                            sell_confirmation = Sell_Confirmation(
                                f"Sell {len(manual_sell_selected)} selected items?"
                            )
                            sell_confirmation_action = "manual"
                            inventory_open = False
                        continue
                    slot_index = inventory_window.get_slot_index_at_position(
                        event.pos, screen
                    )
                    items = player_data.inventory["plr_inv"]
                    if inventory_window.active_tab == "Gear":
                        window_rect = pygame.Rect(
                            0,0,
                            inventory_window.width,
                            inventory_window.height
                        )
                        window_rect.center = screen.get_rect().center
                        inventory_index = inventory_window.gear_window.get_inv_index_at_pos(
                            event.pos,
                            window_rect,
                            player_data.inventory
                        )
                    else:
                        inventory_index = inventory_window.get_inv_index_at_slot(slot_index)

                    if inventory_index is not None and inventory_index < len(items):
                        if (
                            not items[inventory_index].get("locked", False)
                            and selling_events.is_sellable_gear(items[inventory_index])
                            ):
                            if inventory_index in manual_sell_selected:
                                manual_sell_selected.remove(inventory_index)
                            else:
                                manual_sell_selected.add(inventory_index)

                    dragging_inventory_index = None
                    continue

                #Quick Transfer System
                if (
                    inventory_window.active_tab == "Gear"
                    and pygame.key.get_mods() & pygame.KMOD_SHIFT
                ):
                    window_rect = pygame.Rect(
                        0,0,
                        inventory_window.width,
                        inventory_window.height
                    )
                    window_rect.center = screen.get_rect().center

                    shift_source = None
                    shift_index = None

                    shift_toolbar_index = toolbar.get_slot_index_at_pos(event.pos)
                    shift_equipment_slot = inventory_window.gear_window.get_equipment_slot_at_pos(
                        event.pos,
                        window_rect
                    )
                    shift_inventory_index = inventory_window.gear_window.get_inv_index_at_pos(
                        event.pos,
                        window_rect,
                        player_data.inventory
                    )

                    if shift_toolbar_index is not None:
                        shift_source, shift_index = "toolbar", shift_toolbar_index
                    elif shift_equipment_slot is not None:
                        shift_source, shift_index = "equipment", shift_equipment_slot
                    elif shift_inventory_index is not None:
                        shift_source, shift_index = "inventory", shift_inventory_index

                    if shift_source is not None:
                        if quick_transfer.transfer_item(shift_source, shift_index):
                            player_data.save_inventory
                        elif (
                            shift_source == "equipment"
                            and not player_data.valid_change_equipment(shift_index)
                        ):
                            sell_notifications.add_notif(
                                message = "Free Up Backpack Slots First!",
                                border_color = (255, 70 ,70),
                                shake = True
                            )
                    continue
                
                #Checks filtering system
                
                if inventory_window.active_tab == "Gear":
                    window_rect = pygame.Rect(
                        0,0,
                        inventory_window.width,
                        inventory_window.height
                    )
                    window_rect.center = screen.get_rect().center
                    equipment_slot = inventory_window.gear_window.get_equipment_slot_at_pos(
                        event.pos,
                        window_rect
                    )
                    if equipment_slot is not None:
                        equipped_item = player_data.inventory["equipped_gear"].get(
                            equipment_slot
                        )
                        if equipped_item is not None:
                            dragging_equipment_slot = equipment_slot
                            continue

                if inventory_window.active_tab == "Gear":
                    toolbar_index = toolbar.get_slot_index_at_pos(event.pos)
                    toolbar_slots = player_data.inventory["toolbar_slots"]

                    if (
                        toolbar_index is not None
                        and toolbar_slots[toolbar_index] is not None
                    ):
                        dragging_toolbar_index = toolbar_index
                        continue

                sort_choice = inventory_window.sort_dropdown.handle_event(event)

                if sort_choice is not None:
                    items = player_data.inventory["plr_inv"]
                    player_data.inventory["plr_inv"] = (
                        inventory_sorting.sort_inventory(items, sort_choice)
                    )   
                    player_data.save_inventory()

                else:
                    if inventory_window.active_tab == "Gear":
                        window_rect = pygame.Rect(
                            0,0,
                            inventory_window.width,
                            inventory_window.height
                        )
                        window_rect.center = screen.get_rect().center
                        slot_index = inventory_window.gear_window.get_inv_index_at_pos(
                            event.pos,
                            window_rect,
                            player_data.inventory
                        )
                    else:
                        slot_index = inventory_window.get_slot_index_at_position(
                            event.pos, screen
                        )

                        slot_index = inventory_window.get_inv_index_at_slot(
                            slot_index
                        )
                    items = player_data.inventory["plr_inv"]

                    if slot_index is not None and slot_index < len(items):
                        dragging_inventory_index = slot_index
                    else:
                        dragging_inventory_index = None

            #Locking Mechanism (For GEars)
            elif (
                inventory_open
                and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 3
                and not manual_sell_mode
                ): 
                items = player_data.inventory["plr_inv"]

                if inventory_window.active_tab == "Gear":
                    window_rect = pygame.Rect(
                        0,0,
                        inventory_window.width,
                        inventory_window.height
                    )
                    window_rect.center = screen.get_rect().center
                    inventory_index = inventory_window.gear_window.get_inv_index_at_pos(
                        event.pos,
                        window_rect,
                        player_data.inventory
                    )
                else:
                    slot_index = inventory_window.get_slot_index_at_position(
                        event.pos,
                        screen
                    )
                    inventory_index = inventory_window.get_inv_index_at_slot(slot_index)


                if inventory_index is not None and inventory_index < len(items):
                    item = items[inventory_index]
                    item["locked"] = not item.get("locked", False)
                    player_data.save_inventory()

            elif inventory_open:
                continue

            elif sell_menu_open and event.type == pygame.MOUSEWHEEL:
                market_panel.handle_event(event)
            
            elif sell_menu_open and event.type == pygame.MOUSEBUTTONDOWN:
                choice = market_panel.handle_event(event)

                if choice == "reroll":
                    if player_data.chips < fish_market.market.reroll_cost:
                        sell_notifications.add_notif(
                            message = "Not enough Chips!",
                            border_color = (255, 70, 70),
                            shake = True
                        )
                    else:
                        player_data.chips -= fish_market.market.reroll_cost
                        fish_market.market.reroll()
                        player_data.save_inventory()

                        sell_notifications.add_notif(
                            message = "Fish Market Rerolled!",
                            border_color = (70, 200, 120)
                        )
                elif choice != "reroll":
                    choice = sell_menu.handle_event(event)

                if choice == "everything":
                    sell_confirmation = Sell_Confirmation(
                        "Are you sure you want to sell ALL Unlocked Items?"
                    )
                    sell_confirmation_action = "everything"
                    sell_menu_open = False
                elif choice == "worth":
                    value_info = selling_events.calculate_unlocked_val(player_data)
                    sell_notifications.add_notif(
                        message = (
                            f"Inventory Worth: {value_info['coins']:,} Coins, "
                            f"{value_info['chips']:,} Chips"
                        ),
                        border_color= (70,200,120)
                    )
                    sell_menu_open = False

                elif choice == "cancel":
                    sell_menu_open = False

                elif choice == "manual":
                    manual_sell_mode = True
                    manual_sell_selected.clear()
                    inventory_open = True
                    sell_menu_open = False
                elif choice is not None and choice != "reroll":
                    sell_menu_open = False
            elif sell_confirmation and event.type == pygame.MOUSEBUTTONDOWN:
                choice = mouse_events.confirmation_click(event, sell_confirmation)

                if choice == "no":
                    if sell_confirmation_action == "manual":
                        #reopens inv and keeps current selection
                        inventory_open = True
                        manual_sell_mode = True
                    elif sell_confirmation_action is None:
                        selling_events.cancel_sell_stone(player_data, sell_item_index)
                    
                    if sell_confirmation_action == "buy":
                        pending_purchase = None
                    sell_confirmation = False
                    sell_confirmation_action = None

                elif choice == "yes":
                    if sell_confirmation_action == "buy":
                        if pending_purchase is not None:
                            item_to_buy = dict(pending_purchase)
                            if player_data.cash < item_to_buy["price"]:
                                sell_notifications.add_notif(
                                    message="Not enough cash!",
                                    border_color=(255, 70, 70),
                                    shake=True
                                )
                            elif player_data.add_to_inventory(item_to_buy) is not False:
                                player_data.cash -= item_to_buy["price"]
                                player_data.save_inventory()
                                sell_notifications.add_notif(
                                    message=f"Purchased {item_to_buy['name']}!",
                                    border_color=(70, 200, 120)
                                )
                            else:
                                sell_notifications.add_notif(
                                    message="Inventory is full!",
                                    border_color=(255, 70, 70),
                                    shake=True
                                )

                        pending_purchase = None

                    elif sell_confirmation_action == "everything":
                        sale_info = selling_events.sell_all_unlocked(player_data)

                        if sale_info["count"] > 0:
                            sell_notifications.add_notif(
                                message=(
                                    f"Sold {sale_info['count']} items! "
                                    f"+{sale_info['coins']:,} Coins, "
                                    f"+{sale_info['chips']:,} Chips."
                                ),
                                border_color=(70, 200, 120)
                            )
                        else:
                            sell_notifications.add_notif(
                                message="There are no unlocked items to sell.",
                                border_color=(255, 70, 70)
                            )

                    elif sell_confirmation_action == "manual":
                        sale_info = selling_events.sell_selected_items(
                            player_data, manual_sell_selected
                        )

                        if sale_info["count"] > 0:
                            sell_notifications.add_notif(
                                message=(
                                    f"Sold {sale_info['count']} items! "
                                    f"+{sale_info['coins']:,} Coins, "
                                    f"+{sale_info['chips']:,} Chips."
                                ),
                                border_color=(70, 200, 120)
                            )
                        else:
                            sell_notifications.add_notif(
                                message="No selected items could be sold.",
                                border_color=(255, 70, 70),
                                shake=True
                            )

                        inventory_open = False
                        manual_sell_mode = False
                        manual_sell_selected.clear()

                    else:
                        sale_info = selling_events.accept_sell_stone(
                            player_data, sell_item_index
                        )

                        if sale_info is not None:
                            sell_notifications.add_notif(
                                sale_info["name"],
                                sale_info["price"],
                                sale_info["currency"]
                            )
                    sell_confirmation = False
                    sell_confirmation_action = None
                continue

            if casting_minigame is not None and (
                event.type == pygame.KEYDOWN
                or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)
            ):
                casting_minigame.handle_event(event)
                if casting_minigame.finished:
                    if not casting_minigame.cancelled:
                        casting_result = casting_minigame.result
                        fishing_system.start()
                        toss_start_time = pygame.time.get_ticks()
                    else:
                        casting_result = 1.0
                    casting_minigame = None
                continue

            #USE SELECTED CONSUMABLE:
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and not inventory_open
                and not shop_open
                and not sell_menu_open
                and not sell_confirmation
                and casting_minigame is None
            ):
                player_data.use_consumable(toolbar.selected_slot)

            #CLICK TO CAST:
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and not inventory_open
                and not shop_open
                and not sell_menu_open
                and not sell_confirmation
                and casting_minigame is None
            ):
                click_world_x = event.pos[0] + round(camera_offset_x)
                click_world_y = event.pos[1] + round(camera_offset_y)

                held_item = player_data.inventory["toolbar_slots"][toolbar.selected_slot]
                held_consumable = (
                    held_item is not None
                    and str(held_item.get("category", "")).upper() in {"CONSUMABLE", "CONSUMABLES"}
                )

                if held_consumable:
                    pass
                

                elif (
                world.is_water(click_world_x, click_world_y)
                and not world.blocked_by_object(click_world_x, click_world_y)
                ):
                    try_start_casting((click_world_x, click_world_y))
                else:
                    sell_notifications.add_notif(
                        message = "Click on the water to fish!",
                        border_color = (255, 70, 70),
                        shake = True
                    )

            
            
            #SHOP MECHANIC:
            if shop_open and not sell_confirmation:
                purchase = shop_window.handle_event(event)
                if purchase == "reroll":
                    if player_data.chips < shop_stock.reroll_cost:
                        sell_notifications.add_notif(
                            message = "Not enough chips!",
                            border_color = (255, 70, 70),
                            shake = True
                        )
                    else:
                        player_data.chips -= shop_stock.reroll_cost
                        shop_stock.reroll()
                        shop_window.set_stock(shop_stock.stock)
                        sell_notifications.add_notif(
                            message = "Shop has been restocked!",
                            border_color = (70, 200, 120)
                        )
                elif purchase is not None:
                    pending_purchase = purchase
                    sell_confirmation = Sell_Confirmation(
                        f"Buy {purchase['name']} for ${purchase['price']}?"
                    )
                    sell_confirmation_action = "buy"
                
            

            #---------------
            elif event.type == pygame.KEYDOWN: #Key pressed events

                #NOTE: When Escape key is pressed

                if keyboard_events.quit_game_key(event):
                    game_running = False
    
                #Toolbar Slot selection:
                if pygame.K_1 <= event.key <= pygame.K_5:
                    toolbar.select_slot(event.key - pygame.K_1)
                # NOTE: CASTING MINIGAME SYSTEM
            


                fish_popup = keyboard_events.popup_skip_key(event, fish_popup)


                if event.key == pygame.K_q: #For selling Fishes (ALSO ADD SCRAPS AND GEMSTONES FUCTION)
                    if keyboard_events.sell_key(
                        event,
                        debug_mode,
                        vendor_proximity,
                        player_world_rect
                    ):
                        sell_menu_open = True
                    else:
                        sell_notifications.add_notif(
                            message = "You need to be near the Selling Vendor!",
                            border_color = (255, 70, 70),
                            shake = True
                        )

                    
                debug_mode = keyboard_events.debug_key(event, debug_mode, fishing_system)


                shop_open = keyboard_events.shop_key(event, shop_open, fishing_shop_proximity, player_world_rect)
    

                


                    
        
    #FISHING RESULTS
        if fishing_system.update():
            base_luck = casting_result if casting_result is not None else 1.0
            luck_bonus = 1 + player_data.get_total_stat("Luck") / 100
            mutation_bonus = player_data.get_total_stat("Mutation Bonus")
            caught_fish = fishing_system.choose_fish(
                luck_multi = base_luck * luck_bonus,
                mutation_bonus = mutation_bonus
            )
            casting_result = 1.0

            if not player_data.add_to_inventory(caught_fish):
                print("Inventory Full.")
                        
            fish_popup = FishPopUp(caught_fish)

        if(
            fish_popup is not None
            and pygame.time.get_ticks() - fish_popup.cooldown_start >= fish_popup.cooldown_ms
        ):
            fish_popup = None

           
                




    #----------------------------------------#


        #NOTE: DIRECTIONAL MOVEMENT SYSTEM:
        keys = pygame.key.get_pressed()

        direction = pygame.Vector2(
            keys[pygame.K_d] - keys[pygame.K_a], #X axis
            keys[pygame.K_s] - keys[pygame.K_w] #Y Axis
        )

        if inventory_open or casting_minigame is not None or sell_menu_open:
            direction.update(0,0)

        if direction.length_squared() > 0:
            direction.normalize_ip()

        #Walkspeed formula: base speed + Gear Bonus
        new_walkspeed = player_data.walkspeed * (
            1 + player_data.get_total_stat("Walkspeed") / 100
        )
        player_speed = new_walkspeed

        pos_before_movement = pygame.Vector2(player_pos)

        #NOTE: Horizontal Movement Checker:
        old_x = player_pos.x #note that old_x is just the current x position of the player pos, along with the old_y but for y axis 
        player_pos.x += direction.x * player_speed *dt

        if not collisions.is_walkable((player_pos.x , player_pos.y),player, walkable_area, obstacles):
            player_pos.x = old_x



        #NOTE: Vertical Movement Checker:
        old_y = player_pos.y
        player_pos.y += direction.y * player_speed *dt

        if not collisions.is_walkable((player_pos.x , player_pos.y),player, walkable_area, obstacles):
            player_pos.y = old_y


        player_world_rect.topleft =(
            round(player_pos.x ),
            round(player_pos.y)
        )

        #ROD LINE LIMIT (cant walk further.)

        if (fishing_system.is_casting or fishing_system.is_fishing) and cast_target is not None:
            dx = cast_target[0] - player_world_rect.centerx
            dy = cast_target[1] - player_world_rect.centery
            if (dx * dx + dy * dy) ** 0.5 > ROD_LINE_LENGTH:
                player_pos.update(pos_before_movement)
                player_world_rect.topleft = (
                    round(player_pos.x),
                    round(player_pos.y)
                )
                line_warning()

        #shop closes when you go away
        if shop_open and not fishing_shop_proximity.colliderect(player_world_rect):
            shop_open = False









     #----------------------------------------#

    #NOTE: RENDERING!!!

        #NOTE: WATER BACKGROUND
        screen.fill(MENU_BACKGROUND_COLOR) 
        

        #NOTE: CAMERA OFFSET
        camera_offset_x = (
            player_pos.x + player.width /2 - WIDTH / 2
        )

        camera_offset_y = (
            player_pos.y + player.height /2 - HEIGHT /2
        )

        #NOTE: THE NEW MAP (tiles and objects from the editor)
        world.draw_tiles(
            screen, round(camera_offset_x), 
            round(camera_offset_y))
        world.draw_objects(
            screen,
            round(camera_offset_x),
            round(camera_offset_y),
            over_player = False
            )

        #NOTE: Player center.
        player.center =  (WIDTH //2 , HEIGHT //2)
        player_color = (255, 0, 0)
        pygame.draw.rect(screen, player_color, player)

        world.draw_objects(
            screen, 
            round(camera_offset_x), 
            round(camera_offset_y),
            over_player = True)


        #--------------------------------------#
        #NOTE: CASTING SYSTEM (The one where u toss the hook) + will put this in fishing.py later

        if cast_target is not None and(
            fishing_system.is_casting or fishing_system.is_fishing
        ):
            land_x = cast_target[0] - round(camera_offset_x)
            land_y = cast_target[1] - round(camera_offset_y)
            start_x, start_y = player.center

            #Randomized
            time = min(1.0, (pygame.time.get_ticks() - toss_start_time) / 400)

                #Arc (for toss)
            arc_height = 60 * 4 * time * (1 - time)
            bob_x = start_x + (land_x - start_x) * time
            bob_y = start_y + (land_y - start_y) * time - arc_height
            if time >= 1.0:
                bob_y += math.sin(pygame.time.get_ticks() / 250) * 4

            pygame.draw.circle(
                screen, (255, 80, 80), (round(bob_x), round(bob_y)), 6
            )

            arc_points = []
            steps = 20

            for interval in range(steps + 1):
                progress = time * interval / steps
                x = start_x + (land_x - start_x) * progress
                y = start_y + (land_y - start_y) * progress - 240 * progress * (1 - progress)
                arc_points.append((round(x), round(y)))

            pygame.draw.lines(screen, (230, 230, 230), False, arc_points, 2)
            pygame.draw.circle(screen, (255, 80, 80), (round(bob_x), round(bob_y)), 6)


        #NOTE: GUIS

        #Casting Minigame
        if casting_minigame is not None:
            casting_minigame.draw(screen)
        fishing_system.draw(screen)
        
        #(Fish Cooldown)
        if fish_popup is not None:
            fish_popup.draw(screen, dt)




        if fish_popup is None:
            if fishing_prompt_delay_start is None:
                fishing_prompt_delay_start = pygame.time.get_ticks()

        else:
            fishing_prompt_delay_start = None


            # FISHING PROMPT:
        fishing_prompt_conditions = (
            (
                dock.colliderect(player_world_rect)
                or world.is_near_water(player_world_rect)
            )
            and not fishing_system.is_casting
            and not fishing_system.is_fishing
            and fish_popup is None
            and fishing_prompt_delay_start is not None
            and pygame.time.get_ticks() - fishing_prompt_delay_start >= 500
            and casting_minigame is None
        ) 
        if fishing_prompt_conditions:
            if player_data.get_regular_inventory_count() >= player_data.get_max_slots():
                inventory_full_prompt.draw(screen)
                fishing_prompt_was_visible = False

            else:
                if not fishing_prompt_was_visible:
                    fishing_prompt.start_animation()

                fishing_prompt_was_visible = True
                fishing_prompt.draw(screen, dt)

        else:
            fishing_prompt_was_visible = False
                



        #OPENS SELL NEAR VENDOR
        sell_prompt_conditions = (
            vendor_proximity.colliderect(player_world_rect)
        and not sell_menu_open
        and not sell_confirmation
        )

        if sell_prompt_conditions:
            if not sell_prompt_was_visible:
                sell_prompt.start_animation()

            sell_prompt_was_visible = True 
            sell_prompt.draw(screen, dt)

        else:
                sell_prompt_was_visible = False

        #OPENS SHOP
        shop_prompt_conditions = fishing_shop_proximity.colliderect(player_world_rect)

        if shop_prompt_conditions and not shop_open:
            if not shop_prompt_was_visible:
                shop_prompt.start_animation()

            shop_prompt_was_visible = True
            shop_prompt.draw(screen,dt)

        else:
            shop_prompt_was_visible = False











        #--------HUD BACKGROUND:

        if not shop_open:
            hud_rect = pygame.Rect(WIDTH-360,20, 340, 150)

            # (no panel, text is drawn directly on the screen)
            # HUD TITLE
            title_text = hud_font.render(
                f"FISH N' CHIPS V{GAME_VERSION}", True, (244, 231, 197)
            )



            title_rect = title_text.get_rect(topleft=(20,20))
            pygame.draw.rect(screen, (16, 43, 58), title_rect.inflate(20,16), border_radius=8)
            pygame.draw.rect(screen, (115, 226, 208), title_rect.inflate(20,26), 3, border_radius=8)
            screen.blit(title_text, title_rect)

            #CASH + CHIPS -Improved by Jay LINE 1338-1408

            cash_text = hud_font.render(
                f"CASH: {format_short(player_data.cash)}",
                True,
                (255,213,141)
            )

            chips_text = hud_font.render(
                f"CHIPS: {format_short(player_data.chips)}",
                True,
                (255,213, 141)
            )

            chips_rect = chips_text.get_rect(topright=(WIDTH - 20, 20))
            cash_rect = cash_text.get_rect(
                topright =( chips_rect.left - 20, 20)
            )

            stats_background = cash_rect.union(chips_rect).inflate(24, 16)
            pygame.draw.rect(
                screen,
                (16,43, 58),
                stats_background,
                border_radius=8
            )

            pygame.draw.rect(
                screen,
                (115, 226, 208),
                stats_background,
                3,
                border_radius=8
            )

            screen.blit(cash_text, cash_rect)
            screen.blit(chips_text, chips_rect)

            mouse_pos = pygame.mouse.get_pos()

            tooltip_val = None

            if cash_rect.inflate(24,16).collidepoint(mouse_pos):
                tooltip_val = f"CASH: {player_data.cash:,}"
            elif chips_rect.inflate(24,16).collidepoint(mouse_pos):
                tooltip_val = f"CHIPS: {player_data.chips:,}"

            if tooltip_val is not None:
                tooltip_text = hud_small_font.render(
                    tooltip_val,
                    True,
                    (255,255,255)
                )
                tooltip_rect = tooltip_text.get_rect(
                    topleft=(mouse_pos[0] + 12, mouse_pos[1]+ 12)
                )
                tooltip_box = tooltip_rect.inflate(12,8)
                pygame.draw.rect(screen,
                                (16,43, 58),
                                tooltip_box,
                                border_radius=5
                                
                                )
                pygame.draw.rect(screen,
                (155,226, 208),
                tooltip_rect.inflate(12, 8),
                2,
                border_radius=5                 
                )

                screen.blit(tooltip_text, tooltip_rect)




            #ACTIVE EFFECT INDICATOR
            active_effects = player_data.inventory["active_effects"]

            for index, effect in enumerate(active_effects):
                row, col = divmod(index, 5)
                effect_icon_rect = pygame.Rect(
                    20 + col * 44,
                    HEIGHT - 60 - row * 44,
                    40,
                    40
                )
                pygame.draw.rect(
                    screen,
                    (55, 72, 76),
                    effect_icon_rect,
                    border_radius = 8
                )
                pygame.draw.rect(
                    screen,
                    (180, 177, 201),
                    effect_icon_rect,
                    2,
                    border_radius = 6
                )
                timer_text = hud_small_font.render(
                    f"{round(effect['remaining'])}",
                    True,
                    (255,255,255)
                )
                timer_rect = timer_text.get_rect(
                    midbottom = (
                        effect_icon_rect.centerx,
                        effect_icon_rect.bottom - 2
                    )
                )
                screen.blit(timer_text, timer_rect)

                #EFFECT INFO UPON HOVER.

                if effect_icon_rect.collidepoint(pygame.mouse.get_pos()):
                    effect_name = effect.get("stat", "Unknown")
                    effect_value = effect.get("value", 0)
                    tooltip_text = hud_small_font.render(
                        f"{effect_name} + {effect_value}",
                        True,
                        (255,255,255)
                    )
                    
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    tooltip_rect = tooltip_text.get_rect(
                        topleft = (mouse_x + 12, mouse_y + 12)
                    )

                    pygame.draw.rect(
                        screen,
                        (16,43,58),
                        tooltip_rect.inflate(12, 8),
                        border_radius = 5
                    )
                    screen.blit(tooltip_text, tooltip_rect)


        #SHOP BEING OPEN PRIORITY

        if shop_open:
            shop_window.draw(screen, shop_stock.get_seconds_left(), shop_stock.reroll_cost)
        if sell_menu_open:
            sell_menu.draw(screen)
            market_panel.draw(screen, sell_menu.rect, player_data)
        if sell_confirmation:
            sell_confirmation.draw(screen, dt)
        sell_notifications.draw(screen)





        #INVENTORY:

        if inventory_open:

            hovered_inventory_index = inventory_window.get_slot_index_at_position(
                pygame.mouse.get_pos(), screen
            )


            selected_sale_total = selling_events.calculate_selected_sale_total(
                player_data,
                manual_sell_selected
            )

            inventory_window.draw(
                screen, 
                player_data.inventory,
                hovered_inventory_index,
                dragging_inventory_index,
                selected_indexes= manual_sell_selected,
                manual_sell_mode= manual_sell_mode,
                selected_count=len(manual_sell_selected),
                selected_sale_total = selected_sale_total,
                toolbar_slots=player_data.inventory["toolbar_slots"],
                toolbar_slot_rects=toolbar.slot_rects,
                maximum_slots = player_data.get_max_slots()
                )
        #Draws toolbar Item
        toolbar.draw(
            screen,
            int(dt),
            player_data.inventory["toolbar_slots"],
            dragging_toolbar_index=dragging_toolbar_index
            )

        #CONSUMABLE USE PROMPT
        selected_item = player_data.inventory["toolbar_slots"][toolbar.selected_slot]
        if (
            selected_item is not None
            and 1 <= toolbar.selected_slot <= 4
            and str(selected_item.get("category", "")).upper()
            in {"CONSUMABLE", "CONSUMABLES"}
            and not inventory_open
            and not shop_open
            and not sell_menu_open
            and not sell_confirmation
            and casting_minigame is None
        ):
            use_prompt_text = hud_small_font.render(
                f"Left Click to use {selected_item.get('name', 'item')}!",
                True,
                (255,255,255)
            )
            use_prompt_rect = use_prompt_text.get_rect(
                midbottom = (
                    WIDTH // 2,
                    toolbar.slot_rects[toolbar.selected_slot].top - 8
                )
            )
            screen.blit(use_prompt_text, use_prompt_rect)
            
        #Valid Gear slot Highlight

        if inventory_open and inventory_window.active_tab == "Gear":
            gear_highlight.draw(
                screen,
                inventory_window,
                player_data.inventory,
                dragging_inventory_index,
                dragging_toolbar_index,
                toolbar.slot_rects
            )

            
        #Floating cards
        dragged_item = None

        if inventory_open and inventory_window.active_tab == "Gear":
            if dragging_toolbar_index is not None:
                dragged_item = player_data.inventory["toolbar_slots"][
                    dragging_toolbar_index
                ]
            elif dragging_inventory_index is not None:
                items = player_data.inventory["plr_inv"]
                if 0 <= dragging_inventory_index < len(items):
                    dragged_item = items[dragging_inventory_index]
            elif dragging_equipment_slot is not None:
                equipped_gear = player_data.inventory["equipped_gear"]
                dragged_item = equipped_gear.get(dragging_equipment_slot)
            if dragged_item is not None:
                inventory_window.gear_window.draw_floating_card(
                    screen,
                    dragged_item,
                    inventory_window.text_color
                )



        
        pygame.display.flip()
        player_data.save_inventory()
    pygame.quit()








#eewan ko kung para saan 'to
if __name__ == "__main__":
    if "--editor-demo" in sys.argv:
        sys.argv = [sys.argv[0], "--demo"]   # the editor looks for --demo
        import map_editor.editor             # the editor runs when imported
    else:
        main()
            
