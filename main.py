"GAME NAME: Fish n Chips"
#Hi this is the game
import pygame
import json
import os
import subprocess
import sys



#Imports from other files   

from function import collisions

from classes.ui_handling import gui

from classes.player import character

from classes.fishing import fishing
from classes.fishing.casting_minigame import CastingMinigame
from classes.fishing.fishing_minigame import CircleMinigame, DIFFICULTY
from classes.fishing import fish_market


from classes.ui_handling import inventory_sorting
from classes.ui_handling.hud import HUD


from classes.ui_handling.fishing_ui.inventory_full import InventoryFull
from classes.ui_handling.fishing_ui.inventory_window import InventoryWindow
from classes.ui_handling.fishing_ui.fish_popup import FishPopUp
from classes.ui_handling.fishing_ui.user_toolbar import Toolbar

from classes.ui_handling.fishing_ui.gear_highlight import GearHighlight
from classes.ui_handling.icons import get_item_icon
from classes.world.placeables import PlaceableManager



from classes.ui_handling.menu_icons import MenuIcons
from classes.ui_handling.main_menu import run_main_menu, MainMenu, settings as game_settings
from classes.ui_handling.fish_index import FishIndex


from classes.ui_handling.sales.shop_window import ShopWindow
from classes.ui_handling.sales.sell_notif import Sell_Notification
from classes.ui_handling.sales.sell_menu import SellMenu
from classes.ui_handling.sales.market_panel import MarketPanel
from classes.ui_handling.sales.sell_confirmation import Sell_Confirmation
from classes.ui_handling.sales.shop_stock import ShopStock

from classes.world.world_map import WorldMap, CELL

from events import keyboard_events
from events import inventory_events
from events import mouse_events
from events import selling_events
from events import fast_move

from pathlib import Path

from utility_manager import resource_path, format_short


#Screen Dimensions + update version Number when you release a new version
WIDTH = 1200
HEIGHT = 800
GAME_VERSION = "1.0.10 ALPHA"


FPS = 60
clock = pygame.time.Clock()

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
    cast_basket = None

    catch_minigame = None
    pending_catch = None

    #NOTE: Windows + Game version
    screen = pygame.display.set_mode((WIDTH, HEIGHT))




    pygame.display.set_caption(f"Fish N' Chips V{GAME_VERSION}") #DISPLAY

    #HUD FONTS:
    
    hud_font = pygame.font.SysFont("consolas", 20, bold=True)
    hud_small_font = pygame.font.SysFont("consolas",16)
    placed_font = pygame.font.Font(None, 18)
    hud = HUD(hud_font, hud_small_font, GAME_VERSION)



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
    world = WorldMap(resource_path("projects/MyIsland.fnc"))
    # world = WorldMap(resource_path("projects/MyIsland.fnc"), island="island_4")
    # world = WorldMap(resource_path("projects/MyIsland.fnc"), island="island_1")



    dock = world.zone_group("dock")
    vendor_proximity = world.zone_group("vendor")
    fishing_shop_proximity = world.zone_group("shop")
    menu_icons = MenuIcons()
    fish_index = FishIndex(fish_dictionary)
    paused = False
    pause_menu = MainMenu(screen)
    placeables = PlaceableManager(
        player_data,
        world,
        dock,
        toolbar,
        sell_notifications,
        shop_stock.item_data
    )
    placeables.fish_chooser = fishing_system.choose_fish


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
        player.center = world_bounds.center
        player_pos.update(player.topleft)

    #NOTE: CASTING SYSTEM
    cast_target = None
    toss_start_time = 0
    last_inv_save = 0
    ROD_LINE_LENGTH = 350
    last_line_warning = -10000 #Equals to 10 seconds
    
    camera_zoom = 1.0 #1 is normal, higher = zoomed in
    manual_zoom = 1.0 #Set by scroll Wheel
    camera_offset_x = 0
    camera_offset_y = 0
    aim_offset = pygame.Vector2(0,0) #Camera Aiming Kinda like in Project Zomboid

    def has_equipped_rod():
        rod = player_data.inventory["toolbar_slots"][0]
        return (
            rod is not None
            and str(rod.get("category", "")).upper() == "FISHING ROD"
            and toolbar.selected_slot == 0
        )

    def deliver_catch(fish, basket):
        player_data.record_catches(fish)
        if not placeables.add_catch_to_basket(fish, basket):
            if not player_data.add_to_inventory(fish):
                print("Inventory Full")
        return FishPopUp(fish)

    def minigame_rarity(fish):
        raw = str(fish.get("rarity") or fish.get("Rarity") or "Common")
        for key in DIFFICULTY:
            if key.upper() == raw.upper():
                return key
    PLACEMENT_REACH = 250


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
        nonlocal casting_minigame, cast_target, cast_basket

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

        if not has_equipped_rod():
            sell_notifications.add_notif(
                message = "Equip a Rod to fish!",
                border_color = (255, 70, 70),
                shake = True
            )
            return

        if target is not None:
            dx = target[0] - player_world_rect.centerx
            dy = target[1] - player_world_rect.centery
            if (
                dx * dx + dy * dy
            ) ** 0.5 > ROD_LINE_LENGTH:
                line_warning()
                return

        if (
            player_data.get_regular_inventory_count() < player_data.get_max_slots()
            or placeables.find_open_basket(player_world_rect) is not None
        ):
            cast_basket = placeables.find_open_basket(player_world_rect)
            casting_minigame = CastingMinigame(WIDTH, HEIGHT)

            cast_target = target
            print(f"Cast target: {cast_target}")
#-----------------------------------
    # NOTE: MAIN MENU
    if not run_main_menu(screen, clock):
        pygame.quit()
        return



#-----------------------------------
    #NOTE: Main Game Loop
    while game_running:
        dt = clock.tick(FPS) / 1000
        sell_notifications.update(dt)
        player_data.update_active_effects(dt)
        if shop_stock.update():
            shop_window.set_stock(shop_stock.stock)
        
        fish_market.market.update()
        placeables.update_nets()

        #CAMERA ZOOM ANIMATION
        bite_zoom = 1.1 if fishing_system.bite_time is not None else 1.0
        target_zoom = min(1.5, manual_zoom * bite_zoom)
        camera_zoom += (target_zoom - camera_zoom) * min(1.0, dt * 8)

        if casting_minigame is not None:
            casting_minigame.update(dt)


        #NOTE: Event Handling System

        for event in pygame.event.get():
            #CATCH MINIGAME

            if catch_minigame is not None:
                if event.type == pygame.QUIT:
                    game_running = False
                elif paused and event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    paused = False
                continue



            # Pause menu
            if paused:
                if event.type == pygame.QUIT:
                    game_running = False
                    continue

                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if pause_menu.state == "settings":
                        pause_menu.state = "main"
                    else:
                        paused = False
                    continue

                result = pause_menu.handle_event(event)
                if result == "play":
                    paused = False
                elif result == "quit":
                    game_running = False
                continue

            #Fish Index
            if fish_index.handle_event(event):
                continue

            #Esc cancels casting THEN pause menu
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if casting_minigame is not None:
                    casting_minigame.handle_event(event)
                    if casting_minigame.finished:
                        casting_result = 1.0
                        casting_minigame = None
                    continue

                paused = True
                pause_menu.state = "main"
                continue

            #Clickable Menu

            if(
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and not (shop_open or sell_confirmation)
            ):
                button = menu_icons.clicked(event.pos)
                if button == "Inventory":
                    pygame.event.post(
                        pygame.event.Event(
                            pygame.KEYDOWN,
                            key = pygame.K_TAB
                        )
                    )
                    continue

                elif button == "Fish Index":
                    fish_index.toggle()
                    continue
                elif button == "Settings":
                    paused = True
                    pause_menu.state = "settings"
                    continue
                
                elif button is not None:
                    sell_notifications.add_notif(
                        message = f"{button} is still WIP",
                        border_color = (255, 255, 102)
                    )
                    continue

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

            elif(
                event.type == pygame.MOUSEWHEEL
                and not (inventory_open or shop_open or sell_menu_open or sell_confirmation)
            ):
                manual_zoom = min(1.5, max(0.8, manual_zoom + event.y * 0.1))

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                if not manual_sell_mode:
                    inventory_open = not inventory_open
                    placeables.gear_menu = None

            elif inventory_open and event.type == pygame.MOUSEWHEEL:
                inventory_window.handle_event(event)
                
            elif (
                inventory_open and event.type == pygame.MOUSEBUTTONUP and event.button == 1
            ):
            #DRAGGING EQUIPMENT SLOT:
                if dragging_equipment_slot is not None:
                    inventory_events.handle_equipment_release(
                        event,
                        inventory_window,
                        player_data,
                        screen,
                        dragging_equipment_slot,
                        sell_notifications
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
                                    "PLACEABLE",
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

                #Clicking the basket Menu
                if placeables.gear_menu is not None:
                    placeables.handle_gear_menu_click(event.pos, player_world_rect)
                    continue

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
                            player_data.save_inventory()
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


                # Baskets Options:

                if inventory_window.active_tab == "Gear":
                    window_rect = pygame.Rect(
                        0,0,
                        inventory_window.width,
                        inventory_window.height
                    )
                    window_rect.center = screen.get_rect().center
                    clicked_index = inventory_window.gear_window.get_inv_index_at_pos(
                        event.pos, 
                        window_rect, 
                        player_data.inventory
                    )
                    if (
                        clicked_index is not None
                        and str(items[clicked_index].get("category", "")).upper() == "PLACEABLE"
                    ):
                        placeables.open_gear_menu(items[clicked_index], event.pos)
                        continue

                inventory_events.handle_lock_click(
                    event,
                    inventory_window,
                    player_data,
                    screen
                )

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
                    elif sell_confirmation_action == "pickup":
                        pending_pickup = None
                    sell_confirmation = False
                    sell_confirmation_action = None

                elif choice == "yes":
                    if sell_confirmation_action == "buy":
                        if pending_purchase is not None:
                            item_to_buy = dict(pending_purchase)

                            #Placeable Limits
                            owned_count = sum(
                                int(item.get("quantity", 1))
                                for item in player_data.inventory["plr_inv"]
                                if item.get("name") == item_to_buy["name"]
                            ) + sum(
                                1
                                for item in player_data.inventory["toolbar_slots"]
                                if item is not None and item.get("name") == item_to_buy["name"]
                            ) + sum(
                                1
                                for item in player_data.inventory.get("placed_item", [])
                                if item.get("name") == item_to_buy["name"]
                            )

                            max_owned = (
                                shop_stock.item_data.get("PLACEABLES", {}).get(item_to_buy["name"], {}).get("Max Owned")
                            )

                            if max_owned is not None and owned_count >= max_owned:
                                sell_notifications.add_notif(
                                    message = f"You can only own {max_owned} {item_to_buy['name']}s!",
                                    border_color = (255, 70, 70),
                                    shake = True
                                )

                            elif player_data.cash < item_to_buy["price"]:
                                sell_notifications.add_notif(
                                    message="Not enough cash!",
                                    border_color=(255, 70, 70),
                                    shake=True
                                )
                            elif player_data.add_to_inventory(item_to_buy) is not False:
                                player_data.cash -= item_to_buy["price"]
                                player_data.save_inventory()

                                for shop_item in shop_stock.stock:
                                    if (
                                        shop_item["name"] == item_to_buy["name"]
                                        and shop_item.get("category") == item_to_buy.get("category")
                                        and "stock_left" in shop_item
                                    ):
                                        shop_item["stock_left"] -= 1
                                        break
                                shop_stock.save_state()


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

                    elif sell_confirmation_action == "pickup":
                        if pending_pickup is not None:
                            item = {
                                key: value
                                for key, value in pending_pickup.items()
                                if key not in ("x", "y", "gear_slot", "last_checked")
                            }

                            if player_data.add_to_inventory(item) is not False:
                                placeables.remove(pending_pickup)
                                sell_notifications.add_notif(
                                    message = f"Picked up {item['name']}.",
                                    border_color = (70, 200, 100)
                                )
                            else:
                                sell_notifications.add_notif(
                                    message = "No Room to pick that up!",
                                    border_color = (255, 70,70),
                                    shake = True
                                )
                        pending_pickup = None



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

            # RIGHT CLICK TO PICK UP
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 3
                and not inventory_open
                and not shop_open
                and not sell_menu_open
                and not sell_confirmation
                and casting_minigame is None
            ):
                placed = (
                    placeables.inspecting
                    if placeables.window_contains(event.pos)
                    else placeables.find_placed_item_at(
                    event.pos[0] / camera_zoom + camera_offset_x,
                    event.pos[1] / camera_zoom + camera_offset_y
                    )
                )

                if placed is not None:
                    dx = placed["x"] - player_world_rect.centerx
                    dy = placed["y"] - player_world_rect.centery

                    if (dx * dx + dy *dy) ** 0.5 > PLACEMENT_REACH:
                        sell_notifications.add_notif(
                            message = "Too far to pick up!",
                            border_color = (255, 70, 70),
                            shake = True
                        )
                    else:
                        pending_pickup = placed
                        sell_confirmation = Sell_Confirmation(f"Pick up {placed['name']}?")
                        sell_confirmation_action = "pickup"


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
                click_world_x = round(event.pos[0] / camera_zoom + camera_offset_x)
                click_world_y = round(event.pos[1] / camera_zoom + camera_offset_y)

                held_item = player_data.inventory["toolbar_slots"][toolbar.selected_slot]
                held_consumable = (
                    held_item is not None
                    and str(held_item.get("category", "")).upper() in {"CONSUMABLE", "CONSUMABLES"}
                )

                held_placable = (
                    held_item is not None
                    and str(held_item.get("category", "")).upper() == "PLACEABLE"
                )

                if held_placable:
                    placeables.place_held(
                        click_world_x,
                        click_world_y,
                        player_world_rect,
                        PLACEMENT_REACH
                        
                        )

                elif held_consumable:
                    pass #NOTE: DONT REMOVE THIS PASS CRO



                elif (
                world.is_water(click_world_x, click_world_y)
                and not world.blocked_by_object(click_world_x, click_world_y)
                ):
                    try_start_casting((click_world_x, click_world_y))
                
                elif not has_equipped_rod():
                    sell_notifications.add_notif(
                        message = "Equip a Rod to fish!",
                        border_color = (255, 70, 70),
                        shake = True
                    )
                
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

                #Open the basket window
                if event.key == pygame.K_e and not (shop_open or sell_menu_open or sell_confirmation):
                    placeables.open_inspect(player_world_rect)
    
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

                    
                previous_debug = debug_mode
                debug_mode = keyboard_events.debug_key(event, debug_mode, fishing_system)

                if debug_mode != previous_debug and game_settings["debug_notify"]:
                    sell_notifications.add_notif(
                        message = f"Debug Mode: {'Active' if debug_mode else 'Inactive'}",
                        border_color = (255, 255, 102)
                    )


                shop_open = keyboard_events.shop_key(event, shop_open, fishing_shop_proximity, player_world_rect)
    

                


                    
        
    #FISHING RESULTS
        if not paused and fishing_system.update():
            base_luck = casting_result if casting_result is not None else 1.0
            luck_bonus = 1 + player_data.get_total_stat("Luck") / 100
            mutation_bonus = player_data.get_total_stat("Mutation Bonus")
            caught_fish = fishing_system.choose_fish(
                luck_multi=base_luck * luck_bonus,
                mutation_bonus=mutation_bonus
            )
            casting_result = 1.0

            basket = cast_basket
            cast_basket = None

            if debug_mode and game_settings["skip_catch_minigame"]:
                fish_popup = deliver_catch(caught_fish, basket)

            else:
                pending_catch = {"fish": caught_fish, "basket": basket}
                catch_minigame = CircleMinigame(
                    minigame_rarity(caught_fish), (WIDTH, HEIGHT)
                )
                catch_minigame.start()

        if catch_minigame is not None and not paused:
            result = catch_minigame.update(dt, pygame.mouse.get_pos())

            if result is not None:
                catch_minigame.end()
                catch_minigame = None
                fish = pending_catch["fish"]
                basket = pending_catch["basket"]
                pending_catch = None

                if result == "caught":
                    fish_popup = deliver_catch(fish, basket)
                else:
                    sell_notifications.add_notif(
                        message=f"The {fish.get('name', 'fish')} Got away...",
                        border_color=(255, 70, 70),
                        shake=True
                    )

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

        if paused or inventory_open or casting_minigame is not None or sell_menu_open or catch_minigame is not None:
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


        
        #NOTE: WORLD SURFACE (for zooming in and out)
        view_width = round(WIDTH/camera_zoom)
        view_height = round(HEIGHT/camera_zoom)
        world_surface = pygame.Surface((view_width, view_height))
        world_surface.fill(MENU_BACKGROUND_COLOR)



        #NOTE: CAMERA OFFSET
        camera_offset_x = (
            player_pos.x + player.width /2 - view_width / 2
        )

        camera_offset_y = (
            player_pos.y + player.height /2 - view_height /2
        )

        #NOTE: AIM OFFSET
        target_aim = pygame.Vector2(0,0)
        menu_open = inventory_open or shop_open or sell_menu_open or sell_confirmation

        if has_equipped_rod() and not menu_open:
            from_center = (
                pygame.Vector2(pygame.mouse.get_pos())
                - pygame.Vector2(WIDTH/2, HEIGHT/2)
            )
            distance = from_center.length()

            if distance > 350: #Dead zone AKA wont be affected
                from_center.scale_to_length(
                    min(300,
                    (distance - 350) * 0.2)
                )
                target_aim = from_center

        aim_offset += (target_aim - aim_offset) * min(1.0, dt * 2.5)
        camera_offset_x += aim_offset.x
        camera_offset_y += aim_offset.y


        #NOTE: THE NEW MAP (tiles and objects from the editor)
        world.draw_tiles(
            world_surface, round(camera_offset_x), 
            round(camera_offset_y))
        
        world.draw_objects(
            world_surface,
            round(camera_offset_x),
            round(camera_offset_y),
            over_player = False
            )




        #NOTE: Player center.
        player.center =  (
            view_width // 2 - round(aim_offset.x),
            view_height // 2 - round(aim_offset.y)
        )
        player_color = (255, 0, 0)
        pygame.draw.rect(world_surface, player_color, player)


        #NOTE: PLACED ITEMS (Drawn in the world.)

        placeables.draw_placed_item(
            world_surface,
            camera_offset_x,
            camera_offset_y
        )


        world.draw_objects(
            world_surface, 
            round(camera_offset_x), 
            round(camera_offset_y),
            over_player = True)


        #--------------------------------------#
        #NOTE: BOBBER (drawn from fishing.py)
        fishing_system.draw_bobber(
            world_surface,
            player.center,
            cast_target,
            (round(camera_offset_x), round(camera_offset_y))
        )

        if camera_zoom == 1.0:
            screen.blit(world_surface, (0,0))
        else:
            screen.blit(
                pygame.transform.scale(world_surface, (WIDTH, HEIGHT)),
                (0,0)
            )

        #NOTE: GUIS

        #Casting Minigame
        if casting_minigame is not None:
            casting_minigame.draw(screen)
        fishing_system.draw(screen)

        #Catch Minigame
        if catch_minigame is not None:
            catch_minigame.draw(screen, pygame.mouse.get_pos())
        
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
        if fishing_prompt_conditions and catch_minigame is None:
            if (
                player_data.get_regular_inventory_count() >= player_data.get_max_slots()
                and placeables.find_open_basket(player_world_rect) is None
                ):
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
            hud.draw(
                screen,
                player_data,
                WIDTH,
                HEIGHT
            )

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


        # BASKET INSPECT HINT
        held_for_hint = player_data.inventory["toolbar_slots"][toolbar.selected_slot]
        hint_y = toolbar.slot_rects[toolbar.selected_slot].top - 8

        if (
            held_for_hint is not None
            and str(held_for_hint.get("category", "")).upper() in {"CONSUMABLE", "CONSUMABLES"}
        ):
            hint_y -= 26

        if not (
            inventory_open 
            or shop_open
            or sell_menu_open
            or sell_confirmation
        ):
            placeables.draw_inspect_prompt(screen, player_world_rect, hint_y)
            placeables.draw_inspect_window(screen, player_world_rect, camera_offset_x, camera_offset_y, camera_zoom)

        #Net hover window
        if not (
            inventory_open 
            or shop_open 
            or sell_menu_open 
            or sell_confirmation
            ):
            placeables.draw_net_hover(
                screen,
                camera_offset_x,
                camera_offset_y,
                camera_zoom,
                pygame.mouse.get_pos()
            )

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

            #Basket Meny (Gear Tab)
            if inventory_open:
                placeables.draw_gear_menu(screen)
            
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


        fish_index.draw(screen, player_data.inventory.get("fish_index", {}))
        menu_icons.draw(screen)

        if paused:
            dim = pygame.Surface(
                (WIDTH, HEIGHT),
                pygame.SRCALPHA
            )
            dim.fill((0, 0, 0, 128))
            screen.blit(dim, (0,0))

            if pause_menu.state == "main":
                pause_menu.draw_main(pygame.mouse.get_pos(), "Paused")
            else:
                pause_menu.draw_settings(pygame.mouse.get_pos())

        pygame.display.flip()
        #Saving system (Save at most per second)

        now = pygame.time.get_ticks()
        if now - last_inv_save >= 1000:
            player_data.save_inventory()
            last_inv_save = now



    player_data.save_inventory()
    pygame.quit()








#eewan ko kung para saan 'to
if __name__ == "__main__":
    if "--editor-demo" in sys.argv:
        sys.argv = [sys.argv[0], "--demo"]   # the editor looks for --demo
        import map_editor.editor             # the editor runs when imported
    else:
        main()
            
