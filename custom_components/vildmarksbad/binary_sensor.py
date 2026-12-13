from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([HeatPlanned(coordinator, "heat_planned"), Fault(coordinator, "fault")])


class HeatPlanned(BathEntity, BinarySensorEntity):
    @property
    def is_on(self):
        return self.coordinator.data["want_heat"]


class Fault(BathEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self):
        return self.coordinator.data["fault"] is not None
