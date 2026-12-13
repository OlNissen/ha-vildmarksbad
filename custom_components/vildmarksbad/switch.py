from homeassistant.components.switch import SwitchEntity

from .const import DAYS
from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [Flag(coordinator, "trial"), Flag(coordinator, "empty")]
        + [BathDay(coordinator, day, name) for day, name in enumerate(DAYS)]
    )


class Flag(BathEntity, SwitchEntity):
    """En indstilling, der er slaaet til eller fra."""

    @property
    def is_on(self):
        return self.coordinator.settings[self._key]

    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_set(self._key, True)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_set(self._key, False)


class BathDay(BathEntity, SwitchEntity):
    def __init__(self, coordinator, day, name):
        super().__init__(coordinator, f"day_{name}")
        self._day = day

    @property
    def is_on(self):
        return self.coordinator.settings["days"][str(self._day)]["on"]

    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_set_day(self._day, "on", True)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_set_day(self._day, "on", False)
