#Does teh fast select in the toolbar (done by Shift + Click)


class QuickTransferManager:
    def __init__(self):
        self.containers = {}
        self.routes = {}

    def register (self, name, container, target_location):
        self.containers[name] = container
        self.routes[name] = target_location

    def transfer_item(self, source_slot, index):
        source = self.containers.get(source_slot)
        if source is None:
            return False

        item = source.get_item(index)
        if item is None:
            return False
        can_take = getattr(source, "can_take", None)
        if can_take is not None and not can_take(index):
            return False
        for destination_name in self.routes.get(source_slot, []):
            destination = self.containers.get(destination_name)
            if destination is None:
                continue
            if destination.can_accept(item):
                source.take_item(index)
                destination.put_item(item)
                return True
        return False

class InventoryArea:
    def __init__(self, player_data):
        self.player_data = player_data

    def get_item(self, index):
        items = self.player_data.inventory["plr_inv"]
        if 0 <= index < len(items):
            return items[index]
        return None

    def take_item(self, index):
        return self.player_data.inventory["plr_inv"].pop(index)

    def can_accept(self, item):
        player = self.player_data
        if player.is_gear_storage_item(item):
            return player.get_gear_storage_count() < 20
        return (
            player.get_regular_inventory_count()
            < player.get_max_slots()
        )

    def put_item(self, item):
        return self.player_data.add_to_inventory(item)

class ToolbarArea:
    def __init__(self, player_data, toolbar):
        self.player_data = player_data
        self.toolbar = toolbar

    def _slots(self):
        return self.player_data.inventory["toolbar_slots"]

    def find_free_slot(self, item):
        for index, slot_item in enumerate(self._slots()):
            if slot_item is None and self.toolbar.can_place_in_slot(item, index):
                return index
        return None

    def get_item(self, index):
        slots = self._slots()
        if 0 <= index < len(slots):
            return slots[index]
        return None

    def take_item(self, index):
        slots = self._slots()
        item = slots[index]
        slots[index] = None
        return item

    def can_accept(self, item):
        return self.find_free_slot(item) is not None

    def put_item(self, item):
        index = self.find_free_slot(item)
        if index is None:
            return False
        self._slots()[index] = item
        return True

class EquipmentArea:
    def __init__(self, player_data):
        self.player_data = player_data

    def _equipped_gear(self):
        return self.player_data.inventory["equipped_gear"]

    def _find_slot_for(self, item):
        category = str(item.get("category", "")).upper()
        for slot_name in self._equipped_gear():
            if slot_name.upper() == category:
                return slot_name
        return None

    def get_item(self, slot_name):
        return self._equipped_gear().get(slot_name)

    def can_take(self, slot_name):
        return self.player_data.valid_change_equipment(slot_name)

    def take_item(self, slot_name):
        item = self._equipped_gear()[slot_name]
        self._equipped_gear()[slot_name] = None
        return item

    def can_accept(self, item):
        slot_name = self._find_slot_for(item)
        return slot_name is not None and self._equipped_gear()[slot_name] is None

    def put_item(self, item):
        slot_name = self._find_slot_for(item)
        if slot_name is None or self._equipped_gear()[slot_name] is not None:
            return False
        self._equipped_gear()[slot_name] = item
        return True