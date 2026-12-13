from homeassistant.components.select import SelectEntity

from .const import MODES
from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ModeSelect(entry.runtime_data, "mode")])


class ModeSelect(BathEntity, SelectEntity):
    _attr_options = MODES

    @property
    def current_option(self):
        return self.coordinator.settings["mode"]

    async def async_select_option(self, option):
        await self.coordinator.async_set("mode", option)
