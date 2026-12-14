from homeassistant.components.number import NumberEntity

from .entity import BathEntity
from .maintenance import ADDITIONS, MEASUREMENTS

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
    "cheap_temp": (35, 41, 0.5, "°C"),
    "overtemp": (41, 45, 0.5, "°C"),
    "relay_warn": (60, 105, 1, "°C"),
    "night_temp": (35, 41, 0.5, "°C"),
    "mix_minutes": (0, 120, 5, "min"),
    "water_test_days": (0, 30, 1, "d"),
    "filter_clean_days": (0, 180, 1, "d"),
    "filter_clean_baths": (0, 50, 1, None),
    "partial_baths": (0, 100, 1, None),
    "water_change_baths": (0, 300, 5, None),
    "water_change_days": (0, 365, 1, "d"),
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [Setting(coordinator, key) for key in NUMBERS]
        + [Measurement(coordinator, key) for key in MEASUREMENTS]
        + [Addition(coordinator, key) for key in ADDITIONS]
        + [Bathers(coordinator, "bathers")]
    )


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


class Measurement(BathEntity, NumberEntity):
    """Tal fra teststrimlen. Gemmes foerst med knappen "Gem maaling"."""

    _attr_mode = "box"

    def __init__(self, coordinator, key):
        super().__init__(coordinator, f"value_{key}")
        self._measure = key
        low, high, step, unit = MEASUREMENTS[key][:4]
        self._attr_native_min_value, self._attr_native_max_value = low, high
        self._attr_native_step, self._attr_native_unit_of_measurement = step, unit

    @property
    def available(self):
        chosen = self._measure in self.coordinator.enabled_measurements()
        return getattr(super(), "available", True) and chosen

    @property
    def native_value(self):
        return self.coordinator.entered.get(self._measure)

    async def async_set_native_value(self, value):
        await self.coordinator.async_enter(self._measure, value)


class Addition(BathEntity, NumberEntity):
    """Hvad der er haeldt i vandet. Gemmes sammen med maalingen."""

    _attr_mode = "box"
    _attr_native_min_value = 0

    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        high, step, unit = ADDITIONS[key][:3]
        self._attr_native_max_value, self._attr_native_step = high, step
        self._attr_native_unit_of_measurement = unit

    @property
    def available(self):
        return getattr(super(), "available", True) and self._key in self.coordinator.enabled_additions()

    @property
    def native_value(self):
        return self.coordinator.entered.get(self._key)

    async def async_set_native_value(self, value):
        await self.coordinator.async_enter(self._key, value)


class Bathers(BathEntity, NumberEntity):
    """Antal i det seneste bad; 0 hvis ingen var i."""

    _attr_mode = "box"
    _attr_native_min_value = 0
    _attr_native_max_value = 12
    _attr_native_step = 1

    @property
    def native_value(self):
        return self.coordinator.care.bathers

    async def async_set_native_value(self, value):
        await self.coordinator.async_set_bathers(int(value))
