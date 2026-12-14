from homeassistant.components.number import NumberEntity

from .entity import BathEntity

# key: (min, max, trin, enhed)
NUMBERS = {
    "target": (30, 41, 0.5, "°C"),
    "min_temp": (5, 39, 1, "°C"),
    "duration": (1, 12, 0.5, "h"),
    "max_price": (0, 10, 0.05, "DKK/kWh"),
    "circulation_hours": (0, 12, 1, "h"),
    "circulation_minutes": (6, 30, 1, "min"),
    "filter_day": (0, 24, 0.5, "h"),
    "smart_min": (25, 40, 0.5, "°C"),
    "filter_week": (0, 100, 1, "h"),
    "water_test_days": (0, 30, 1, "d"),
    "filter_clean_days": (0, 90, 1, "d"),
    "water_change_days": (0, 365, 1, "d"),
}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Setting(entry.runtime_data, key) for key in NUMBERS)


class Setting(BathEntity, NumberEntity):
    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        (
            self._attr_native_min_value,
            self._attr_native_max_value,
            self._attr_native_step,
            self._attr_native_unit_of_measurement,
        ) = NUMBERS[key]

    @property
    def native_value(self):
        return self.coordinator.settings[self._key]

    async def async_set_native_value(self, value):
        await self.coordinator.async_set(self._key, value)
