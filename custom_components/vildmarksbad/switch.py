from homeassistant.components.switch import SwitchEntity

from .const import DAYS
from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [Boost(coordinator, "boost")]
        + [BathDay(coordinator, day, name) for day, name in enumerate(DAYS)]
    )


class Boost(BathEntity, SwitchEntity):
    """Varm op nu, uanset pris. Slaar fra, naar maalet er naaet."""

    @property
    def is_on(self):
        return self.coordinator.settings["boost"]

    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_set("boost", True)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_set("boost", False)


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
