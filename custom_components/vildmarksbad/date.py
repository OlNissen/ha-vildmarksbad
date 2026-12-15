from datetime import date

from homeassistant.components.date import DateEntity

from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [
            WaterChanged(coordinator, "water_changed"),
            Holiday(coordinator, "vacation_from"),
            Holiday(coordinator, "vacation_back"),
        ]
    )


class WaterChanged(BathEntity, DateEntity):
    """Hvornaar vandet sidst blev skiftet. Kan rettes."""

    @property
    def native_value(self):
        return date.fromisoformat(self.coordinator.care.done["water_change"])

    async def async_set_value(self, value):
        await self.coordinator.async_set_water_changed(value)


class Holiday(BathEntity, DateEntity):
    """Feriens fra-dato og den foerste dag hjemme igen."""

    _attr_icon = "mdi:palm-tree"

    @property
    def native_value(self):
        value = self.coordinator.settings[self._key]
        return date.fromisoformat(value) if value else None

    async def async_set_value(self, value):
        await self.coordinator.async_set(self._key, value.isoformat())
