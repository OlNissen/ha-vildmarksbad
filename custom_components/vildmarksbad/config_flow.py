from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import const as c
from .maintenance import ADDITIONS, MEASUREMENTS

# Foreslaas, hvis de findes i denne installation.
SUGGESTED = {
    c.CONF_TEMP: "sensor.vildmarksbad_temperatur",
    c.CONF_SECOND_TEMP: "sensor.vildmarksbad_varme_temperatur",
    c.CONF_OUTDOOR: "sensor.netatmo_favourite_weather_stations_nfws_avg_temperature",
    c.CONF_WEATHER: "weather.forecast_home",
    c.CONF_RELAY_TEMP: None,
    c.CONF_BOX_TEMP: None,
    c.CONF_PRICE: "sensor.elpris",
    c.CONF_HEATER: "switch.vildmarksbad_varme",
    c.CONF_PUMP: "switch.vildmarksbad_pumpe",
    c.CONF_PUMP_POWER: "sensor.vildmarksbad_pumpe_effekt",
    c.CONF_HEATER_POWER: "sensor.vildmarksbad_varme_effekt",
    c.CONF_FLOW: "binary_sensor.vildmarksbad_flow",
    c.CONF_OVERHEAT: [
        "binary_sensor.vildmarksbad_varme_overheating",
        "binary_sensor.vildmarksbad_pumpe_overheating",
    ],
}


def _schema(hass, current: dict) -> vol.Schema:
    def entity(domain, multiple=False):
        return selector.EntitySelector(
            selector.EntitySelectorConfig(domain=domain, multiple=multiple)
        )

    def number(low, high, unit):
        return selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=low, max=high, unit_of_measurement=unit, mode=selector.NumberSelectorMode.BOX
            )
        )

    def mark(kind, key):
        value = current.get(key)
        if not current:
            found = SUGGESTED.get(key)
            if isinstance(found, list):
                value = [e for e in found if hass.states.get(e)] or None
            elif found and hass.states.get(found):
                value = found
        return kind(key, description={"suggested_value": value})

    def required(key, fallback):
        return vol.Required(key, default=current.get(key, fallback))

    return vol.Schema(
        {
            mark(vol.Required, c.CONF_TEMP): entity("sensor"),
            mark(vol.Optional, c.CONF_SECOND_TEMP): entity("sensor"),
            mark(vol.Required, c.CONF_OUTDOOR): entity("sensor"),
            mark(vol.Optional, c.CONF_WEATHER): entity("weather"),
            mark(vol.Optional, c.CONF_RELAY_TEMP): entity("sensor"),
            mark(vol.Optional, c.CONF_BOX_TEMP): entity("sensor"),
            mark(vol.Required, c.CONF_PRICE): entity("sensor"),
            mark(vol.Required, c.CONF_HEATER): entity("switch"),
            mark(vol.Required, c.CONF_PUMP): entity("switch"),
            mark(vol.Optional, c.CONF_PUMP_POWER): entity("sensor"),
            mark(vol.Optional, c.CONF_HEATER_POWER): entity("sensor"),
            mark(vol.Optional, c.CONF_FLOW): entity("binary_sensor"),
            mark(vol.Optional, c.CONF_OVERHEAT): entity("binary_sensor", True),
            required(c.CONF_OVERTEMP, c.PLAN_MAX): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=c.PLAN_MAX, max=c.OVERTEMP_MAX, step=0.5, unit_of_measurement="°C",
                    mode=selector.NumberSelectorMode.SLIDER,
                )
            ),
            required(c.CONF_LITRES, 1000): number(200, 5000, "L"),
            required(c.CONF_WATTS, 1700): number(500, 20000, "W"),
            required(c.CONF_PUMP_MIN_WATTS, 20): number(1, 1000, "W"),
            vol.Optional(
                c.CONF_SHELLY_HOST,
                description={"suggested_value": current.get(c.CONF_SHELLY_HOST)},
            ): selector.TextSelector(),
            required(c.CONF_SHELLY_ID, 1): number(0, 3, ""),
            vol.Optional(
                c.CONF_NOTIFY,
                description={"suggested_value": current.get(c.CONF_NOTIFY)},
            ): selector.TextSelector(),
            vol.Optional(
                c.CONF_NOTIFY_READY,
                description={"suggested_value": current.get(c.CONF_NOTIFY_READY)},
            ): selector.TextSelector(),
            vol.Optional(
                c.CONF_MEASUREMENTS,
                description={"suggested_value": current.get(c.CONF_MEASUREMENTS, c.DEFAULT_MEASUREMENTS)},
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(MEASUREMENTS),
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                    translation_key="measurements",
                )
            ),
            vol.Optional(
                c.CONF_ADDITIONS,
                description={"suggested_value": current.get(c.CONF_ADDITIONS, c.DEFAULT_ADDITIONS)},
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(ADDITIONS),
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                    translation_key="additions",
                )
            ),
        }
    )


class VildmarksbadConfigFlow(ConfigFlow, domain=c.DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input[c.CONF_HEATER])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="Advanced Hot Tub", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema(self.hass, {}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return VildmarksbadOptionsFlow()


class VildmarksbadOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            # Ryddede valg skal ikke komme tilbage fra den oprindelige opsaetning.
            cleared = {key: None for key in SUGGESTED if key not in user_input}
            cleared.setdefault(c.CONF_SHELLY_HOST, None)
            cleared.setdefault(c.CONF_NOTIFY, None)
            cleared.setdefault(c.CONF_NOTIFY_READY, None)
            cleared.setdefault(c.CONF_MEASUREMENTS, [])
            cleared.setdefault(c.CONF_ADDITIONS, [])
            return self.async_create_entry(data={**cleared, **user_input})
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(self.hass, current))
