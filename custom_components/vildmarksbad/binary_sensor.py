from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
            HeatPlanned(coordinator, "heat_planned"),
            Fault(coordinator, "fault"),
            Maintenance(coordinator, "maintenance"),
            CheapPower(coordinator, "cheap_power"),
        ])


class HeatPlanned(BathEntity, BinarySensorEntity):
    @property
    def is_on(self):
        return self.coordinator.data["want_heat"]


class Fault(BathEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self):
        return self.coordinator.data["fault"] is not None


class Maintenance(BathEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:broom"

    @property
    def is_on(self):
        return bool(self.coordinator.data["maintenance"]["overdue"])

    @property
    def extra_state_attributes(self):
        return {"opgaver": self.coordinator.data["maintenance"]["overdue"]}


class CheapPower(BathEntity, BinarySensorEntity):
    """Der varmes ekstra, fordi stroemmen er meget billig."""

    _attr_icon = "mdi:piggy-bank"

    @property
    def is_on(self):
        return self.coordinator.data["cheap"]["active"]

    @property
    def extra_state_attributes(self):
        cheap = self.coordinator.data["cheap"]
        return {
            "graense": None if cheap["limit"] is None else round(cheap["limit"], 3),
            "pris_nu": None if cheap["price"] is None else round(cheap["price"], 3),
        }
