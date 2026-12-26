"""Koerer styringen og entiteterne mod en efterligning af Home Assistant.

Det fanger programfejl, men er ikke en test mod en rigtig Home Assistant.
"""
import asyncio
import importlib
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parents[1]))

CLOCK = [datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)]


class _Coordinator:
    def __init__(self, hass, logger, **kwargs):
        self.hass = hass
        self.config_entry = kwargs["config_entry"]
        self.data = None

    def __class_getitem__(cls, item):
        return cls

    async def async_refresh(self):
        self.data = await self._async_update_data()


class _Entity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    def __class_getitem__(cls, item):
        return cls


class _Store:
    def __init__(self, *args):
        self.saved = None

    async def async_load(self):
        return self.saved

    async def async_save(self, data):
        self.saved = data


def _stub(name, **attributes):
    module = types.ModuleType(name)
    module.__dict__.update(attributes)
    module.__getattr__ = lambda attr: MagicMock(name=f"{name}.{attr}")
    sys.modules[name] = module
    parent, _, child = name.rpartition(".")
    if parent:
        setattr(sys.modules[parent], child, module)


def _install_stubs():
    _stub("voluptuous")
    _stub("homeassistant")
    _stub("homeassistant.const", EVENT_HOMEASSISTANT_STOP="stop")
    _stub("homeassistant.core", callback=lambda f: f)
    _stub("homeassistant.config_entries", ConfigFlow=type("F", (), {"__init_subclass__": classmethod(lambda cls, **k: None)}), OptionsFlow=object)
    _stub("homeassistant.helpers")
    _stub("homeassistant.helpers.selector")
    _stub("homeassistant.helpers.aiohttp_client", async_get_clientsession=lambda hass: hass.session)
    _stub("homeassistant.helpers.event", async_track_state_change_event=lambda *a: None)
    _stub("homeassistant.helpers.storage", Store=_Store)
    _stub("homeassistant.helpers.device_registry", DeviceInfo=dict)
    _stub(
        "homeassistant.helpers.update_coordinator",
        DataUpdateCoordinator=_Coordinator,
        CoordinatorEntity=_Entity,
    )
    _stub("homeassistant.util")
    _stub(
        "homeassistant.util.dt",
        utcnow=lambda: CLOCK[0],
        as_local=lambda value: value,
        as_utc=lambda value: value.astimezone(timezone.utc),
        get_default_time_zone=lambda: timezone.utc,
    )
    _stub("homeassistant.components")
    _stub("homeassistant.components.persistent_notification")
    for name in ("frontend", "http", "lovelace", "lovelace.const", "lovelace.resources"):
        _stub(f"homeassistant.components.{name}")
    _stub("homeassistant.components.lovelace.dashboard", LovelaceStorage=object)
    _stub("homeassistant.helpers.config_validation")
    _stub("homeassistant.helpers.typing")
    for name, classes in {
        "sensor": ["SensorEntity"],
        "binary_sensor": ["BinarySensorEntity"],
        "button": ["ButtonEntity"],
        "select": ["SelectEntity"],
        "number": ["NumberEntity"],
        "switch": ["SwitchEntity"],
        "time": ["TimeEntity"],
        "datetime": ["DateTimeEntity"],
        "date": ["DateEntity"],
    }.items():
        _stub(f"homeassistant.components.{name}", **{c: type(c, (), {}) for c in classes})


_install_stubs()
PKG = "custom_components.vildmarksbad"
const = importlib.import_module(f"{PKG}.const")
coordinator_module = importlib.import_module(f"{PKG}.coordinator")
importlib.import_module(f"{PKG}.config_flow")


class State:
    def __init__(self, state, attributes=None):
        self.state = state
        self.attributes = attributes or {}


class Session:
    """Efterligner Shelly'ens RPC."""

    def __init__(self, hass):
        self.hass, self.up, self.requests = hass, True, []

    def get(self, url, params):
        self.requests.append((url, params))
        session = self

        class Response:
            async def __aenter__(self):
                if not session.up:
                    raise OSError("nede")
                session.hass.values["switch.heater"] = State("on")
                return self

            async def __aexit__(self, *args):
                return False

            def raise_for_status(self):
                pass

        return Response()


class Hass:
    def __init__(self):
        self.calls = []
        self.session = Session(self)
        self.values = {}
        self.states = types.SimpleNamespace(get=self.values.get)
        self.services = types.SimpleNamespace(async_call=self._call)
        self.bus = types.SimpleNamespace(async_listen=lambda *a: None)

    async def _call(self, domain, service, data, blocking):
        on = service == "turn_on"
        self.calls.append((data["entity_id"], on))
        self.values[data["entity_id"]] = State("on" if on else "off")
        if data["entity_id"] == "switch.pump":
            self.values["sensor.pump_w"] = State("30" if on else "0")
            self.values["binary_sensor.flow"] = State("on" if on else "off")

    async def async_add_executor_job(self, job):
        return job()


CONF = {
    const.CONF_TEMP: "sensor.temp",
    const.CONF_OUTDOOR: "sensor.out",
    const.CONF_PRICE: "sensor.price",
    const.CONF_HEATER: "switch.heater",
    const.CONF_PUMP: "switch.pump",
    const.CONF_PUMP_POWER: "sensor.pump_w",
    const.CONF_FLOW: "binary_sensor.flow",
    const.CONF_LITRES: 1000,
    const.CONF_WATTS: 1700,
    const.CONF_PUMP_MIN_WATTS: 20,
}


def prices(value):
    return State(
        str(value),
        {
            "raw_today": [
                {"hour": f"2026-12-13T{h:02d}:00:00+00:00", "price": value} for h in range(24)
            ]
        },
    )


class SmokeTest(unittest.TestCase):
    def setUp(self):
        CLOCK[0] = datetime(2026, 12, 13, 12, 1, tzinfo=timezone.utc)
        self.hass = Hass()
        self.hass.values.update(
            {
                "sensor.temp": State("30"),
                "sensor.out": State("5"),
                "sensor.price": prices(2.0),
                "switch.heater": State("off"),
                "switch.pump": State("off"),
                "sensor.pump_w": State("0"),
                "binary_sensor.flow": State("off"),
            }
        )
        entry = types.SimpleNamespace(
            data=CONF, options={}, entry_id="abc", async_on_unload=lambda f: None
        )
        self.co = coordinator_module.Coordinator(self.hass, entry)
        entry.runtime_data = self.co
        self.entry = entry
        self.run_async(self.co.async_setup())

    def run_async(self, coroutine):
        return asyncio.run(coroutine)

    def set(self, key, value):
        self.run_async(self.co.async_set(key, value))

    def tick(self, seconds=30):
        CLOCK[0] += timedelta(seconds=seconds)
        self.run_async(self.co.async_refresh())
        return self.co.data["state"]

    def on(self, entity_id):
        return self.hass.values[entity_id].state == "on"

    def test_trial_run_never_touches_relays(self):
        self.set("mode", "bade")
        self.assertEqual(self.tick(), "ville_varme")
        self.assertEqual(self.hass.calls, [])

    def test_bathe_starts_pump_then_heater(self):
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        self.assertTrue(self.on("switch.heater"))
        self.assertEqual(self.hass.calls[:2], [("switch.pump", True), ("switch.heater", True)])

    def test_eco_respects_max_price(self):
        self.set("trial", False)
        self.set("mode", "eco")
        self.tick()
        self.assertFalse(self.on("switch.heater"))
        self.set("max_price", 2.5)
        self.tick()
        self.tick()
        self.assertTrue(self.on("switch.heater"))

    def test_eco_without_prices_does_not_heat(self):
        self.hass.values["sensor.price"] = State("unavailable")
        self.set("mode", "eco")
        self.assertEqual(self.tick(), "ville_vente")

    def test_frost_protection_beats_max_price(self):
        self.hass.values["sensor.temp"] = State("3")
        self.set("mode", "eco")
        self.assertEqual(self.tick(), "ville_varme")

    def test_drained_and_back_to_trial(self):
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        self.set("empty", True)
        self.assertFalse(self.on("switch.heater"))
        self.assertFalse(self.on("switch.pump"))
        self.assertEqual(self.tick(), "toemt")
        self.set("empty", False)
        self.tick(600)
        self.tick()
        self.assertTrue(self.on("switch.heater"))
        self.set("trial", True)
        self.assertFalse(self.on("switch.heater"))
        self.assertTrue(self.on("switch.pump"))  # efterloeb
        self.tick(301)
        self.assertFalse(self.on("switch.pump"))
        calls = len(self.hass.calls)
        self.tick()
        self.assertEqual(len(self.hass.calls), calls)

    def test_shutdown_turns_heater_off_for_good(self):
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        self.run_async(self.co.async_shutdown_heater())
        self.tick()
        self.assertFalse(self.on("switch.heater"))

    def test_changed_volume_replaces_learned_values(self):
        self.co.model.heat_rate = 2.0
        self.set("target", 39)
        saved = self.co._store.saved
        for litres, expected in ((1000, 2.0), (1600, 1700 / (1600 * 1.163))):
            entry = types.SimpleNamespace(
                data={**CONF, const.CONF_LITRES: litres}, options={}, entry_id="abc",
                async_on_unload=lambda f: None,
            )
            again = coordinator_module.Coordinator(self.hass, entry)
            again._store.saved = saved
            self.run_async(again.async_setup())
            self.assertAlmostEqual(again.model.heat_rate, expected)

    def test_shelly_failsafe_is_renewed_every_tick(self):
        self.co.conf.update({const.CONF_SHELLY_HOST: "10.0.0.5", const.CONF_SHELLY_ID: 1.0})
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        before = len(self.hass.session.requests)
        self.assertEqual(self.tick(), "varmer")
        self.assertEqual(len(self.hass.session.requests), before + 1)
        url, params = self.hass.session.requests[-1]
        self.assertEqual(url, "http://10.0.0.5/rpc/Switch.Set")
        self.assertEqual(params, {"id": "1", "on": "true", "toggle_after": "300"})
        self.assertNotIn(("switch.heater", True), self.hass.calls)

    def test_no_heating_when_shelly_does_not_answer(self):
        self.co.conf[const.CONF_SHELLY_HOST] = "10.0.0.5"
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        self.hass.session.up = False
        self.assertEqual(self.tick(), "shelly_svarer_ikke")
        self.assertFalse(self.on("switch.heater"))

    def test_missing_second_sensor_stops_heating(self):
        self.co.conf[const.CONF_SECOND_TEMP] = "sensor.temp2"
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        self.assertFalse(self.on("switch.heater"))

    def test_filter_runs_pump_without_heat(self):
        self.set("circulation_hours", 0)
        self.set("trial", False)
        self.set("filter_day", 1.0)
        self.tick()
        self.tick()
        self.assertTrue(self.on("switch.pump"))
        self.assertFalse(self.on("switch.heater"))
        self.tick()
        self.assertGreater(self.co.data["runtime"][0], 0)

    def test_unavailable_equipment_is_not_a_flow_fault(self):
        self.set("mode", "bade")
        self.hass.values["binary_sensor.flow"] = State("unavailable")
        self.set("trial", False)
        self.hass.values["binary_sensor.flow"] = State("unavailable")
        self.assertEqual(self.tick(), "venter_paa_udstyr")
        self.assertEqual(self.tick(120), "venter_paa_udstyr")
        self.assertIsNone(self.co.data["fault"])
        self.assertFalse(self.on("switch.heater"))

    def test_usage_is_measured_and_priced(self):
        self.hass.values["switch.heater"] = State("on")
        self.tick()
        self.tick(60)
        kwh, cost = self.co.data["used"]["today"]
        self.assertAlmostEqual(kwh, 1.7 * 60 / 3600, places=4)
        self.assertAlmostEqual(cost, kwh * 2.0, places=4)
        self.assertTrue(self.co.data["forecast"])

    def test_prices_arriving_late_are_used_at_once(self):
        self.hass.values["sensor.price"] = State("unavailable")
        self.tick()
        self.assertTrue(self.co.data["prices_missing"])
        self.hass.values["sensor.price"] = prices(2.0)
        self.tick()
        self.assertFalse(self.co.data["prices_missing"])

    def test_old_stored_loss_is_dropped_once(self):
        default = self.co.model.loss
        self.co._store.saved = {"loss": 0.005, "heat_rate": 0.9, "specs": [1000, 1700]}
        asyncio.run(self.co.async_setup())
        self.assertEqual((self.co.model.loss, self.co.model.heat_rate), (default, 0.9))
        self.co._store.saved = {"loss": 0.005, "model": 2}
        asyncio.run(self.co.async_setup())
        self.assertEqual(self.co.model.loss, 0.005)

    def test_shutdown_while_heating_is_remembered(self):
        self.set("mode", "bade")
        self.set("trial", False)
        self.tick()
        self.tick()
        self.assertTrue(self.on("switch.heater"))
        self.assertTrue(self.co._store.saved["control"]["heating"])
        asyncio.run(self.co.async_shutdown_heater())
        self.assertFalse(self.on("switch.heater"))
        self.assertIsNotNone(self.co._store.saved["control"]["afterrun"])

    def test_bathing_button_heats_and_runs_out(self):
        self.set("circulation_hours", 0)
        self.set("trial", False)
        self.hass.values["sensor.price"] = prices(9.0)
        asyncio.run(self.co.async_set_bathing(True))
        self.tick()
        self.tick()
        self.assertTrue(self.on("switch.pump"))
        self.assertTrue(self.on("switch.heater"))
        self.tick(4 * 3600)
        self.assertIsNone(self.co.settings["bathing"])
        self.tick()
        self.assertFalse(self.on("switch.heater"))

    def test_bathing_button_heats_to_target_then_hysteresis(self):
        self.set("trial", False)
        self.set("target", 41.0)
        self.hass.values["sensor.temp"] = State("40.8")
        asyncio.run(self.co.async_set_bathing(True))
        self.tick()
        self.tick()
        self.assertTrue(self.on("switch.heater"))
        for value in ("41.0", "40.8"):
            self.hass.values["sensor.temp"] = State(value)
            self.tick()
            self.assertFalse(self.on("switch.heater"))

    def test_bathing_button_outlasts_a_short_planned_bath(self):
        self.set("circulation_hours", 0)
        self.set("duration", 1.0)
        self.set("trial", False)
        self.hass.values["sensor.price"] = prices(9.0)
        asyncio.run(self.co.async_set_bathing(True))
        self.tick()
        self.tick()
        self.tick(2 * 3600)
        self.assertIsNotNone(self.co.settings["bathing"])
        self.assertTrue(self.on("switch.pump"))
        self.assertTrue(self.on("switch.heater"))

    def test_bathing_button_can_be_pressed_back(self):
        self.set("trial", False)
        asyncio.run(self.co.async_set_bathing(True))
        self.assertIsNotNone(self.co.bathing_until())
        asyncio.run(self.co.async_set_bathing(False))
        self.assertIsNone(self.co.bathing_until())

    def test_smart_mode_heats_below_floor_only(self):
        self.set("mode", "smart")
        self.set("trial", False)
        self.set("smart_min", 38.0)
        self.tick()
        self.tick()
        self.assertTrue(self.on("switch.heater"))
        self.hass.values["sensor.temp"] = State("41")
        self.tick(600)
        self.assertFalse(self.on("switch.heater"))

    def test_maintenance_reminds_once_and_done_clears(self):
        sent = []

        async def call(domain, service, data, blocking):
            sent.append((domain, service, data["message"]))

        self.hass.services.async_call = call
        self.co.conf[const.CONF_NOTIFY] = "mobile_app_x"
        self.set("trial", True)
        self.co.care.done["water_test"] = "2026-12-01"
        self.tick()
        self.tick()
        self.assertEqual(self.co.data["maintenance"]["overdue"], ["water_test"])
        self.assertEqual(sent, [("notify", "mobile_app_x", "Mål vandet")])
        self.run_async(self.co.async_enter("ph", 7.9))
        self.run_async(self.co.async_enter("hardness", 500))  # slaaet fra, gemmes ikke
        self.run_async(self.co.async_save_measurement())
        self.assertEqual(self.co.data["maintenance"]["overdue"], [])
        self.assertEqual(self.co.care.latest(), {"ph": 7.9})
        self.assertIn("pH 7.9 er for høj", self.co.data["maintenance"]["advice"][0])
        self.co.conf[const.CONF_MEASUREMENTS] = ["hardness"]
        self.assertEqual(self.co.enabled_measurements(), {"hardness"})

    def test_added_chlorine_is_logged_but_is_not_a_test(self):
        self.set("trial", True)
        self.co.care.done["water_test"] = "2026-12-01"
        self.run_async(self.co.async_enter("add_chlorine", 20))
        self.run_async(self.co.async_enter("add_ph_minus", 30))  # ikke valgt
        self.run_async(self.co.async_save_measurement())
        self.assertEqual(self.co.care.log[-1]["add_chlorine"], 20)
        self.assertNotIn("add_ph_minus", self.co.care.log[-1])
        self.assertEqual(self.co.care.done["water_test"], "2026-12-01")
        self.assertEqual(self.co.care.latest(), {})
        self.run_async(self.co.async_enter("add_chlorine", 0))
        self.run_async(self.co.async_save_measurement())
        self.assertEqual(len(self.co.care.log), 1)

    def test_adding_chlorine_runs_the_pump_without_heat(self):
        self.set("trial", False)
        self.set("mode", const.MODE_FROST)
        self.set("circulation_hours", 0)
        self.tick()
        self.assertEqual(self.hass.values["switch.pump"].state, "off")
        self.run_async(self.co.async_enter("add_chlorine", 10))
        self.assertIsNotNone(self.co.mixing_until())
        self.assertFalse(self.co.data["want_heat"])
        self.assertIn(("switch.pump", True), self.hass.calls)
        self.run_async(self.co.async_enter("add_chlorine", 0))  # fortrudt
        self.assertIsNone(self.co.mixing_until())
        self.run_async(self.co.async_enter("add_chlorine", 10))
        CLOCK[0] += timedelta(minutes=31)
        self.assertIsNone(self.co.mixing_until())

    def test_frost_runs_more_often_the_colder_it_is(self):
        every = coordinator_module.frost_every
        self.assertEqual([every(t, 39) for t in (2, -1, -5, -10)], [0, 2, 1, 0.5])
        self.assertEqual([every(t, 10) for t in (2, -1, -5, -10)], [0, 1, 0.5, 0.5])
        self.set("trial", False)
        self.set("circulation_hours", 0)
        self.hass.values["sensor.out"] = State("-1")
        CLOCK[0] = datetime(2026, 12, 13, 14, 2, tzinfo=timezone.utc)
        self.tick()
        self.assertIn(("switch.pump", True), self.hass.calls)

    def test_frost_run_stops_when_pipes_are_flushed_and_learns_from_them(self):
        self.co.conf[const.CONF_SECOND_TEMP] = "sensor.pipe"
        self.set("trial", False)
        self.set("circulation_hours", 0)
        self.hass.values["sensor.out"] = State("-1")
        self.hass.values["sensor.pipe"] = State("28")
        self.hass.values["sensor.temp"] = State("39")
        self.set("mode", const.MODE_FROST)
        CLOCK[0] = datetime(2026, 12, 13, 16, 0, tzinfo=timezone.utc)
        self.co._pipe_temp = None
        self.co._pump_since = (False, CLOCK[0] - timedelta(hours=1))
        self.tick()
        self.assertTrue(self.on("switch.pump"))
        self.hass.values["sensor.pump_w"] = State("34")
        self.hass.values["binary_sensor.flow"] = State("on")
        self.tick()
        self.assertEqual(self.co.data["pipe_temp"], 28)
        self.assertEqual(self.co.data["frost_every"], 4)  # varme roer: laengere pause
        self.hass.values["sensor.pipe"] = State("38.9")
        for _ in range(8):
            self.tick()
        self.assertFalse(self.on("switch.pump"))  # skyllet igennem foer de 10 minutter
        self.hass.values["sensor.pipe"] = State("6")
        self.tick()
        self.assertTrue(self.on("switch.pump"))  # koldt ved foeleren: koer med det samme

    def test_heating_replaces_the_periodic_pump_run(self):
        now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
        self.set("circulation_hours", 12)
        self.co._plan, self.co._last_run = None, None
        self.assertTrue(self.co._circulate(now))
        self.co._last_run = now - timedelta(hours=2)  # har lige koert
        self.assertFalse(self.co._circulate(now))
        self.co._last_run = now - timedelta(hours=7)
        heat = {"start": now + timedelta(hours=3), "end": now + timedelta(hours=4)}
        self.co._plan = types.SimpleNamespace(blocks=lambda: [heat])  # varmen kommer snart
        self.assertFalse(self.co._circulate(now))
        heat["start"], heat["end"] = now + timedelta(hours=8), now + timedelta(hours=9)
        self.assertTrue(self.co._circulate(now))
        self.co._plan = None

    def test_weather_forecast_cools_the_plan_and_warns_of_frost(self):
        from custom_components.vildmarksbad import planner, weather

        now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
        rows = [{"datetime": (now + timedelta(hours=h)).isoformat(), "temperature": 5 - h} for h in range(24)]
        forecast = weather.parse(rows + [{"datetime": "nonsens"}])
        self.assertEqual(weather.outdoor_at(forecast, 6, now, now), 6)  # egen foeler nu
        self.assertEqual(weather.outdoor_at(forecast, 6, now, now + timedelta(hours=12)), -7)
        self.assertEqual(weather.coldest([], 3, now, timedelta(hours=6)), 3)
        self.assertLess(weather.coldest(forecast, 5, now, timedelta(hours=6)), 0)  # frost paa vej
        slots = planner.make_slots(now, timedelta(hours=6), lambda when: (1.0, False))
        mild = planner.thermostat(slots, 38, 10, 40, [False] * len(slots), False, 2, 0.02, 2)
        cold = planner.thermostat(slots, 38, [-10] * len(slots), 40, [False] * len(slots), False, 2, 0.02, 2)
        self.assertLess(cold.temps[-1], mild.temps[-1])

    def test_night_heat_is_stored_above_bath_temperature(self):
        from custom_components.vildmarksbad import planner

        now = datetime(2026, 12, 13, 22, 0, tzinfo=timezone.utc)
        cheap_first = lambda when: (0.2 if when < now + timedelta(hours=4) else 3.0, False)
        slots = planner.make_slots(now, timedelta(hours=12), cheap_first)
        night = [i < 32 for i in range(len(slots))]
        args = (slots, 39.5, 0, [], 39.0, 42, 2.0, 0.02, 2.0)
        plain = planner.plan(*args, ceiling=40)
        stored = planner.plan(*args, ceiling=40, store=41, night=night)
        self.assertLessEqual(max(plain.temps), 40.01)
        self.assertGreater(max(stored.temps), 40.5)
        self.assertLessEqual(max(stored.temps), 41.01)
        self.assertLess(stored.cost, plain.cost)
        bath = planner.Session(now + timedelta(hours=3), now + timedelta(hours=4), 40.0)
        soon = planner.plan(slots, 39.5, 0, [bath], 39.0, 42, 2.0, 0.02, 2.0, ceiling=40, store=41, night=night)
        for slot, top in zip(soon.slots, soon.ceilings):
            if slot.end <= bath.start:
                left = (bath.start - slot.end).total_seconds() / 3600
                self.assertLessEqual(top, 40 + 0.02 * 40 * left + 1e-6)

    def test_overtemperature_only_toward_a_planned_bath(self):
        from custom_components.vildmarksbad import planner

        now = datetime(2026, 12, 13, 22, 0, tzinfo=timezone.utc)
        price = lambda when: (0.2 if when < now + timedelta(hours=8) else 3.0, False)
        slots = planner.make_slots(now, timedelta(hours=22), price)
        night = [i < 32 for i in range(len(slots))]
        bath = planner.Session(now + timedelta(hours=18), now + timedelta(hours=19), 41.0)
        args = (slots, 39.5, -1)
        over = planner.plan(*args, [bath], 30, 41, 0.9, 0.0025, 1.7, ceiling=41, store=45, night=night)
        self.assertGreater(max(over.temps), 41.3)
        self.assertLessEqual(over.temp_at(bath.start), 41.05)
        self.assertEqual(over.shortfalls, [])
        none = planner.plan(*args, [], 30, 41, 0.9, 0.0025, 1.7, ceiling=41, store=45, night=night)
        self.assertLessEqual(max(none.ceilings), 41)

    def test_safety_stop_rises_only_while_storing(self):
        self.assertIsNone(self.co.overtemp())
        self.assertEqual(self.co._max_temp(), 42)
        self.co.conf[const.CONF_OVERTEMP] = 60
        self.assertEqual(self.co.overtemp(), 45)
        self.co.settings["overtemp"] = 43
        self.assertEqual(self.co.overtemp(), 43)
        self.co.settings["overtemp"] = 41  # skyderen kan slaa det fra, men ikke over det tilladte
        self.assertIsNone(self.co.overtemp())
        self.assertEqual(self.co.allowed_overtemp(), 45)
        self.co.settings["overtemp"] = 45
        self.co._plan = types.SimpleNamespace(heat_now=True, ceilings=[43.0])
        self.assertEqual(self.co._max_temp(), 43.5)
        self.co._plan = types.SimpleNamespace(heat_now=True, ceilings=[41.0])
        self.assertEqual(self.co._max_temp(), 42)
        self.co._plan = None

    def test_hot_water_warns_once(self):
        sent = []

        async def call(domain, service, data, **kwargs):
            if domain == "notify":
                sent.append(data["message"])

        self.hass.services.async_call = call
        self.co.conf[const.CONF_NOTIFY] = "notify.mobile_app_x"
        for value, messages in ((41.0, 0), (41.3, 1), (41.5, 1), (41.0, 1), (40.5, 1), (41.4, 2)):
            self.run_async(self.co._watch_hot(value))
            self.assertEqual(len(sent), messages, value)

    def test_afternoon_bath_is_heated_on_cheap_night_power(self):
        from custom_components.vildmarksbad import planner

        now = datetime(2026, 12, 13, 22, 0, tzinfo=timezone.utc)
        price = lambda when: (0.2 if when < now + timedelta(hours=8) else 3.0, False)
        slots = planner.make_slots(now, timedelta(hours=22), price)
        bath = planner.Session(now + timedelta(hours=18), now + timedelta(hours=19), 41.0)
        result = planner.plan(slots, 38.8, -1, [bath], 30, 41, 0.9, 0.0033, 1.7, ceiling=41)
        cheap = sum(h for s, h in zip(result.slots, result.heat) if s.price < 1)
        dear = sum(h for s, h in zip(result.slots, result.heat) if s.price >= 1)
        self.assertGreater(cheap, 2 * dear)
        self.assertEqual(result.shortfalls, [])
        self.assertLessEqual(max(result.temps), 41.01)
        print("\nnatvarme:", cheap, "billige kvarterer,", dear, "dyre")

    def test_price_with_and_without_overtemperature_is_compared(self):
        self.co.conf[const.CONF_OVERTEMP] = 45
        self.set("overtemp", 41)
        self.set("mode", const.MODE_SMART)
        self.tick()
        compare = self.co.data["compare"]
        self.assertEqual((compare["temp"], compare["brugt"]), (45, False))
        self.assertAlmostEqual(compare["forskel"], compare["uden"] - compare["med"], places=1)

    def test_price_forecast_is_compared_with_real_prices(self):
        from datetime import datetime, timedelta, timezone
        log = importlib.import_module(f"{PKG}.forecastlog").ForecastLog()
        day = datetime(2026, 12, 20, tzinfo=timezone.utc)

        def hours(d, level):
            return [{"hour": (d + timedelta(hours=h)).isoformat(), "price": level + (0.5 if h >= 12 else 0)} for h in range(24)]

        ident = lambda value: value
        today = day.date()
        log.record({"forecast": hours(day, 0.3)}, today, ident)
        self.assertIsNone(log.report())  # der er ingen rigtige priser endnu
        log.record({"raw_today": hours(day, 1.3)}, today, ident)
        report = log.report()
        self.assertEqual(report["dage"], 1)
        self.assertAlmostEqual(report["bias"], -1.0, places=2)  # prognosen var for lav
        self.assertAlmostEqual(report["bias_nat"], -1.0, places=2)
        log.record({"forecast": hours(day, 9)}, today, ident)  # en rigtig dag overskrives ikke
        self.assertAlmostEqual(log.report()["bias"], -1.0, places=2)

    def capture_notifications(self):
        sent = []

        async def call(domain, service, data, **kwargs):
            if domain == "notify":
                sent.append(data["message"])

        self.hass.services.async_call = call
        self.co.conf[const.CONF_NOTIFY] = "notify.mobile_app_x"
        return sent

    def test_ready_message_goes_to_the_chosen_phones_only(self):
        calls = []

        async def call(domain, service, data, **kwargs):
            calls.append(service)

        self.hass.services.async_call = call
        self.co.conf[const.CONF_NOTIFY] = "mobile_app_far, mobile_app_mor"
        self.run_async(self.co._notify("fejl"))
        self.run_async(self.co._notify("klar", ready=True))  # ingen valgt: de samme som ellers
        self.assertEqual(calls, ["mobile_app_far", "mobile_app_mor"] * 2)
        calls.clear()
        self.co.conf[const.CONF_NOTIFY_READY] = "notify.mobile_app_mor"
        self.run_async(self.co._notify("fejl"))
        self.run_async(self.co._notify("klar", ready=True))
        self.assertEqual(calls, ["mobile_app_far", "mobile_app_mor", "mobile_app_mor"])

    def test_forgotten_lid_warns_once(self):
        sent = self.capture_notifications()
        for ratio, messages, alarm in ((1.1, 0, False), (1.8, 1, True), (2.2, 1, True), (1.4, 1, True), (1.0, 1, False), (1.7, 2, True)):
            self.co.model.last_ratio = ratio
            self.run_async(self.co._watch_lid())
            self.assertEqual((len(sent), self.co.settings["lid_alarm"]), (messages, alarm), ratio)

    def test_ready_message_comes_once_and_late_warning_only_when_needed(self):
        from custom_components.vildmarksbad import planner

        sent = self.capture_notifications()
        now = datetime(2026, 12, 15, 17, 0, tzinfo=timezone.utc)
        session = planner.Session(now + timedelta(hours=2), now + timedelta(hours=5), 41.0)
        watch = lambda when, temp, until=None: self.run_async(self.co._watch_ready(when, temp, [session], until))
        watch(now, 40.0)
        self.assertEqual(sent, [])  # ikke klar, og for tidligt til en advarsel
        watch(now + timedelta(minutes=10), 41.0)
        watch(now + timedelta(minutes=20), 41.0)
        self.assertEqual(len(sent), 1)
        self.assertIn("klar", sent[0])
        self.co.settings["ready_sent"] = None
        self.co._ready = None
        watch(now + timedelta(hours=1, minutes=5), 39.0)
        watch(now + timedelta(hours=1, minutes=10), 39.0)
        self.assertEqual(len(sent), 2)
        self.assertIn("naar ikke", sent[1])
        self.co.settings["ready_notice"] = False
        self.co.settings["late_sent"] = None
        watch(now + timedelta(hours=1, minutes=20), 39.0)
        self.assertEqual(len(sent), 2)

    def test_vacation_skips_baths_and_only_keeps_frost_protection(self):
        now = CLOCK[0]
        for day in range(7):
            self.run_async(self.co.async_set_day(day, "on", True))
        before = len(self.co.sessions(now))
        today = now.date()
        self.set("vacation", True)
        self.set("vacation_from", today.isoformat())
        self.set("vacation_back", (today + timedelta(days=3)).isoformat())
        self.set("mode", const.MODE_SMART)
        sessions = self.co.sessions(now)
        self.assertLess(len(sessions), before)
        self.assertTrue(all(s.start.date() >= today + timedelta(days=3) for s in sessions))
        self.assertTrue(self.co.vacation(now))
        self.assertEqual(self.co.effective_mode(), const.MODE_PLANNED)
        self.set("vacation_back", (today - timedelta(days=1)).isoformat())  # ferien er slut
        self.assertFalse(self.co.vacation(now))
        self.assertEqual(self.co.effective_mode(), const.MODE_SMART)
        self.assertEqual(len(self.co.sessions(now)), before)

    def test_last_pump_time_is_remembered(self):
        self.assertIsNone(self.co.settings["pump_last"])
        self.hass.values["switch.pump"] = State("on")
        self.hass.values["sensor.pump_w"] = State("34")
        self.tick()
        self.assertEqual(self.co.settings["pump_last"], CLOCK[0].isoformat())
        sensor = importlib.import_module(f"{PKG}.sensor").PumpLastSensor
        self.assertEqual(sensor.native_value.fget(types.SimpleNamespace(coordinator=self.co)), CLOCK[0])

    def test_bathing_button_counts_one_bath(self):
        self.set("trial", True)
        for on in (True, False, True):
            self.run_async(self.co.async_set_bathing(on))
        self.assertEqual((self.co.care.person_baths, self.co.care.filter_baths), (2, 1))
        self.run_async(self.co.async_set_bathers(4))
        self.assertEqual(self.co.care.person_baths, 4)
        self.run_async(self.co.async_set_bathers(0))
        self.assertEqual((self.co.care.person_baths, self.co.care.filter_baths), (0, 0))

    def test_cheap_power_heats_extra_only_when_cheap(self):
        self.set("trial", True)
        self.set("mode", const.MODE_SMART)
        self.set("smart_min", 30)
        self.set("target", 40)
        self.hass.values["sensor.temp"] = State("39")
        cheap = prices(2.0)
        cheap.attributes["raw_today"][12]["price"] = 0.2
        self.hass.values["sensor.price"] = cheap
        self.tick(600)
        self.assertFalse(self.co.data["cheap"]["active"])  # slaaet fra fra start
        self.set("cheap_boost", True)
        self.assertTrue(self.co.data["cheap"]["active"])
        self.assertTrue(self.co.data["want_heat"])
        self.tick(3600)  # prisen er 2.0 igen
        self.assertFalse(self.co.data["cheap"]["active"])

    def test_every_entity_can_be_read(self):
        for day in range(7):
            self.run_async(self.co.async_set_day(day, "on", True))
        for mode in const.MODES:
            self.set("mode", mode)
            entities = []
            for platform in (
                "binary_sensor", "button", "datetime", "number",
                "select", "sensor", "switch", "time",
            ):
                module = importlib.import_module(f"{PKG}.{platform}")
                self.run_async(module.async_setup_entry(self.hass, self.entry, entities.extend))
            for entity in entities:
                self.assertTrue(entity.entity_id.split(".")[1].startswith("badeplan_"))
                for name in ("native_value", "is_on", "current_option", "extra_state_attributes"):
                    getattr(entity, name, None)


if __name__ == "__main__":
    unittest.main()
