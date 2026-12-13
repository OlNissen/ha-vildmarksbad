from datetime import time

from homeassistant.components.time import TimeEntity

from .const import DAYS
from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        ReadyTime(entry.runtime_data, day, name) for day, name in enumerate(DAYS)
    )


class ReadyTime(BathEntity, TimeEntity):
    def __init__(self, coordinator, day, name):
        super().__init__(coordinator, f"time_{name}")
        self._day = day

    @property
    def native_value(self):
        return time.fromisoformat(self.coordinator.settings["days"][str(self._day)]["time"])

    async def async_set_value(self, value):
        await self.coordinator.async_set_day(self._day, "time", value.strftime("%H:%M"))
