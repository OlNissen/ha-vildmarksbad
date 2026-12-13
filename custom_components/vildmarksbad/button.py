from homeassistant.components.button import ButtonEntity

from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ResetFault(entry.runtime_data, "reset_fault")])


class ResetFault(BathEntity, ButtonEntity):
    async def async_press(self):
        await self.coordinator.async_reset_fault()
