from datetime import date

from homeassistant.components.date import DateEntity

from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([WaterChanged(entry.runtime_data, "water_changed")])


class WaterChanged(BathEntity, DateEntity):
    """Hvornaar vandet sidst blev skiftet. Kan rettes."""

    @property
    def native_value(self):
        return date.fromisoformat(self.coordinator.care.done["water_change"])

    async def async_set_value(self, value):
        await self.coordinator.async_set_water_changed(value)
