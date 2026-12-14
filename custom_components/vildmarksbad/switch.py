from homeassistant.components.switch import SwitchEntity

from .const import DAYS
from .entity import BathEntity
from .maintenance import MEASUREMENTS


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [
            Flag(coordinator, "trial"),
            Flag(coordinator, "empty"),
            Flag(coordinator, "cheap_boost"),
            Bathing(coordinator, "bathing"),
        ]
        + [BathDay(coordinator, day, name) for day, name in enumerate(DAYS)]
        + [Flag(coordinator, f"measure_{key}") for key in MEASUREMENTS]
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


class Bathing(BathEntity, SwitchEntity):
    """Jeg gaar i bad nu. Slaar selv fra igen."""

    _attr_icon = "mdi:hot-tub"

    @property
    def is_on(self):
        return bool(self.coordinator.settings["bathing"])

    @property
    def extra_state_attributes(self):
        until = self.coordinator.bathing_until()
        return {"slutter_senest": until.isoformat() if until else None}

    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_set_bathing(True)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_set_bathing(False)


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
