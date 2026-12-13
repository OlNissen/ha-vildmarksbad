from datetime import datetime

from homeassistant.components.datetime import DateTimeEntity

from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ExtraBath(entry.runtime_data, "extra")])


class ExtraBath(BathEntity, DateTimeEntity):
    """Et enkelt bad uden for ugeplanen."""

    @property
    def native_value(self):
        value = self.coordinator.settings["extra"]
        return datetime.fromisoformat(value) if value else None

    async def async_set_value(self, value):
        await self.coordinator.async_set("extra", value.isoformat())
