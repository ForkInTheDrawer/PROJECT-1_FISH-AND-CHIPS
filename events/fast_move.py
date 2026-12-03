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
        for destination_name in self.routes.get(source_slot, []):
            destination = self.containers.get(destination_name)
            if destination is None:
                continue
            if destination.can_accept(item):
                source.take_item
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
            return player.get_gear_Storage_count() < 20
        return (
            player.get_regular_inventory_count()
            < player.inventory["maximum_slots"]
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