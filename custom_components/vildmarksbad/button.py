from homeassistant.components.button import ButtonEntity

from .entity import BathEntity
from .maintenance import TASKS


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        [ResetFault(coordinator, "reset_fault")]
        + [Done(coordinator, f"{task}_done") for task in TASKS]
        + [SaveMeasurement(coordinator, "save_measurement"), Mix(coordinator, "mix")]
    )


class ResetFault(BathEntity, ButtonEntity):
    async def async_press(self):
        await self.coordinator.async_reset_fault()


class Done(BathEntity, ButtonEntity):
    """Markerer en vedligeholdsopgave som gjort i dag."""

    async def async_press(self):
        await self.coordinator.async_done(self._key.removesuffix("_done"))


class SaveMeasurement(BathEntity, ButtonEntity):
    _attr_icon = "mdi:test-tube"

    async def async_press(self):
        await self.coordinator.async_save_measurement()


class Mix(BathEntity, ButtonEntity):
    """Bland vandet nu."""

    _attr_icon = "mdi:pump"

    async def async_press(self):
        await self.coordinator.async_mix()
