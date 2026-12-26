from datetime import date, datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass

from .const import CONF_TEMP, STATES
from .maintenance import MEASUREMENTS, TASKS
from .entity import BathEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities(
        cls(coordinator, key)
        for cls, key in (
            (StatusSensor, "status"),
            (NextHeatSensor, "next_heat"),
            (NextBathSensor, "next_bath"),
            (ExpectedSensor, "expected_temp"),
            (CostSensor, "plan_cost"),
            (EnergySensor, "plan_energy"),
            (ReadySensor, "ready_time"),
            (ReadyCostSensor, "ready_cost"),
            (FilterTodaySensor, "filter_today"),
            (FilterWeekSensor, "filter_week_done"),
            (EnergyTodaySensor, "energy_today"),
            (EnergyWeekSensor, "energy_week"),
            (EnergyMonthSensor, "energy_month"),
            (EnergyYearSensor, "energy_year"),
            (EnergyTotalSensor, "energy_total"),
            (CostTodaySensor, "cost_today"),
            (CostWeekSensor, "cost_week"),
            (CostMonthSensor, "cost_month"),
            (CostYearSensor, "cost_year"),
            (CostTotalSensor, "cost_total"),
            (ForecastSensor, "forecast_cost"),
            (RateSensor, "heat_rate"),
            *((DueSensor, f"{task}_due") for task in TASKS),
            *((LastMeasurement, f"last_{key}") for key in MEASUREMENTS),
            (MeasurementLog, "measurement_log"),
            (WearSensor, "water_wear"),
            (MixSensor, "mix_until"),
            (PumpLastSensor, "pump_last"),
            (RelaySensor, "relay"),
            (OvertempSensor, "overtemp_saving"),
            (ForecastCheckSensor, "forecast_check"),
            (LidSensor, "lid_ratio"),
            (LossSensor, "heat_loss"),
        )
    )


class StatusSensor(BathEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATES

    @property
    def native_value(self):
        return self.coordinator.data["state"]

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {"fejl": data["fault"], "priser_mangler": data["prices_missing"], "frost_hver_timer": data["frost_every"], "roer_temperatur": data["pipe_temp"], "koldest_6_timer": data["coldest"], "vejrudsigt": data["weather"], "kasse_temperatur": data["box_temp"], "ferie": data["vacation"], "temperatur_sensor": self.coordinator.conf[CONF_TEMP]}


class NextHeatSensor(BathEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _unrecorded_attributes = frozenset({"plan", "temperatur"})

    @property
    def native_value(self):
        plan = self.coordinator.data["plan"]
        return plan.next_heat if plan else None

    @property
    def extra_state_attributes(self):
        plan = self.coordinator.data["plan"]
        if not plan:
            return {}
        return {
            "plan": [
                {"start": b["start"].isoformat(), "slut": b["end"].isoformat(), "pris": b["price"]}
                for b in plan.blocks()
            ],
            "temperatur": [
                [s.end.isoformat(), round(t, 1)]
                for s, t in zip(plan.slots, plan.temps)
                if s.end.minute == 0
            ],
        }


class NextBathSensor(BathEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        sessions = self.coordinator.data["sessions"]
        return sessions[0].start if sessions else None


class ExpectedSensor(BathEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = "°C"
    _attr_suggested_display_precision = 1

    @property
    def native_value(self):
        data = self.coordinator.data
        if not data["plan"] or not data["sessions"]:
            return None
        return data["plan"].temp_at(data["sessions"][0].start)


class CostSensor(BathEntity, SensorEntity):
    _attr_native_unit_of_measurement = "DKK"
    _attr_suggested_display_precision = 0

    @property
    def native_value(self):
        data = self.coordinator.data
        return None if not data["plan"] or data["prices_missing"] else data["plan"].cost


class EnergySensor(BathEntity, SensorEntity):
    _attr_native_unit_of_measurement = "kWh"
    _attr_suggested_display_precision = 1

    @property
    def native_value(self):
        plan = self.coordinator.data["plan"]
        return plan.energy_kwh if plan else None


class ReadySensor(BathEntity, SensorEntity):
    """Klar nu?: hvornaar badet tidligst kan vaere varmt."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        ready = self.coordinator.data["ready"]
        return ready[0] if ready else None


class ReadyCostSensor(BathEntity, SensorEntity):
    _attr_native_unit_of_measurement = "DKK"
    _attr_suggested_display_precision = 0

    @property
    def native_value(self):
        ready = self.coordinator.data["ready"]
        return ready[1] if ready else None


class FilterTodaySensor(BathEntity, SensorEntity):
    """Pumpetid i dag. Attributten viser de planlagte filterkoersler."""

    _attr_native_unit_of_measurement = "h"
    _attr_suggested_display_precision = 1
    _unrecorded_attributes = frozenset({"filter"})

    @property
    def native_value(self):
        return self.coordinator.data["runtime"][0]

    @property
    def extra_state_attributes(self):
        return {
            "filter": [
                {"start": start.isoformat(), "slut": end.isoformat()}
                for start, end in self.coordinator.data["filter"]
            ]
        }


class FilterWeekSensor(BathEntity, SensorEntity):
    _attr_native_unit_of_measurement = "h"
    _attr_suggested_display_precision = 1

    @property
    def native_value(self):
        return self.coordinator.data["runtime"][1]


class UsedSensor(BathEntity, SensorEntity):
    """Maalt forbrug eller pris i en periode."""

    period = "today"
    index = 0

    @property
    def native_value(self):
        return self.coordinator.data["used"][self.period][self.index]


class EnergyTodaySensor(UsedSensor):
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = "kWh"
    _attr_suggested_display_precision = 1


class EnergyWeekSensor(EnergyTodaySensor):
    period = "week"


class EnergyMonthSensor(EnergyTodaySensor):
    period = "month"


class EnergyYearSensor(EnergyTodaySensor):
    period = "year"


class EnergyTotalSensor(EnergyTodaySensor):
    """Siden start. Skoenet for et helt aar staar i attributterne."""

    period = "total"
    _attr_suggested_display_precision = 0

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {"siden": data["since"], "skoen_pr_aar": (data["per_year"] or {}).get("kwh")}


class CostTodaySensor(UsedSensor):
    index = 1
    _attr_native_unit_of_measurement = "DKK"
    _attr_suggested_display_precision = 2
    _unrecorded_attributes = frozenset({"dage"})

    @property
    def extra_state_attributes(self):
        return {"dage": self.coordinator.data["history"]}


class CostWeekSensor(UsedSensor):
    period = "week"
    index = 1
    _attr_native_unit_of_measurement = "DKK"
    _attr_suggested_display_precision = 2


class CostMonthSensor(CostWeekSensor):
    period = "month"


class CostYearSensor(CostWeekSensor):
    period = "year"
    _attr_suggested_display_precision = 0


class CostTotalSensor(CostYearSensor):
    period = "total"

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {"siden": data["since"], "skoen_pr_aar": (data["per_year"] or {}).get("kr")}


class ForecastSensor(BathEntity, SensorEntity):
    """Ventet pris de naeste dage. Attributten viser dag for dag."""

    _attr_native_unit_of_measurement = "DKK"
    _attr_suggested_display_precision = 0
    _unrecorded_attributes = frozenset({"dage"})

    @property
    def native_value(self):
        days = self.coordinator.data["forecast"]
        return sum(d["kr"] for d in days) if days else None

    @property
    def extra_state_attributes(self):
        return {"dage": self.coordinator.data["forecast"]}


class DueSensor(BathEntity, SensorEntity):
    """Naeste gang en vedligeholdsopgave skal goeres."""

    _attr_device_class = SensorDeviceClass.DATE

    @property
    def native_value(self):
        return self.coordinator.data["maintenance"]["due"][self._key.removesuffix("_due")]


class LastMeasurement(BathEntity, SensorEntity):
    """Seneste maaling; Home Assistant gemmer historikken til graferne."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        self._attr_native_unit_of_measurement = MEASUREMENTS[key.removeprefix("last_")][3]

    @property
    def available(self):
        chosen = self._key.removeprefix("last_") in self.coordinator.enabled_measurements()
        return getattr(super(), "available", True) and chosen

    @property
    def native_value(self):
        return self.coordinator.care.latest().get(self._key.removeprefix("last_"))


class MeasurementLog(BathEntity, SensorEntity):
    """Dato for seneste maaling, med de sidste 20 maalinger og gode raad."""

    _attr_device_class = SensorDeviceClass.DATE

    @property
    def native_value(self):
        log = self.coordinator.care.log
        return date.fromisoformat(log[-1]["dato"]) if log else None

    @property
    def extra_state_attributes(self):
        return {
            "maalinger": self.coordinator.care.log[-20:][::-1],
            "raad": self.coordinator.data["maintenance"]["advice"],
            "maalt": bool(self.coordinator.care.current()),
        }


class WearSensor(BathEntity, SensorEntity):
    """Hvor brugt vandet er, i procent af graensen for et skift."""

    _attr_native_unit_of_measurement = "%"
    _attr_icon = "mdi:water-percent-alert"

    @property
    def native_value(self):
        return self.coordinator.data["maintenance"]["wear"]

    @property
    def extra_state_attributes(self):
        care = self.coordinator.care
        return {"personbade": round(care.person_baths, 1), "bade_siden_filterrens": care.filter_baths}


class MixSensor(BathEntity, SensorEntity):
    """Hvor laenge pumpen blander."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        return self.coordinator.mixing_until()


class LidSensor(BathEntity, SensorEntity):
    """Seneste afkoling i procent af normalen. Over 160 % tyder paa et glemt laag."""

    _attr_icon = "mdi:hot-tub"
    _attr_native_unit_of_measurement = "%"

    @property
    def native_value(self):
        ratio = self.coordinator.settings["lid_ratio"]
        return round(ratio * 100) if ratio else None

    @property
    def extra_state_attributes(self):
        return {"alarm": self.coordinator.settings["lid_alarm"]}


class ForecastCheckSensor(BathEntity, SensorEntity):
    """Hvor meget prisprognosen ramte ved siden af (gennemsnit, kr/kWh)."""

    _attr_icon = "mdi:chart-bell-curve"
    _attr_native_unit_of_measurement = "DKK/kWh"

    @property
    def native_value(self):
        report = self.coordinator.data["forecast_check"]
        return report["fejl"] if report else None

    @property
    def extra_state_attributes(self):
        return self.coordinator.data["forecast_check"] or {}


class PumpLastSensor(BathEntity, SensorEntity):
    """Hvornaar pumpen sidst koerte, og hvornaar der sidst blev blandet."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        value = self.coordinator.settings["pump_last"]
        return datetime.fromisoformat(value) if value else None

    @property
    def extra_state_attributes(self):
        return {"blandet_til": self.coordinator.settings["mix_until"]}


class RelaySensor(BathEntity, SensorEntity):
    """God, varm eller for varm: relaeet til varmeren."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["god", "varm", "for_varm"]
    _attr_icon = "mdi:thermometer-alert"

    @property
    def native_value(self):
        relay = self.coordinator.data["relay"]
        return relay["state"] if relay else None

    @property
    def extra_state_attributes(self):
        relay = self.coordinator.data["relay"]
        if not relay:
            return {}
        return {"temperatur": relay["temp"], "hoejeste_i_dag": relay["max"], "graense": relay["warn"]}


class OvertempSensor(BathEntity, SensorEntity):
    """Hvad overtemperatur sparer i planen (uden minus med)."""

    _attr_icon = "mdi:scale-balance"

    _attr_native_unit_of_measurement = "DKK"

    @property
    def native_value(self):
        compare = self.coordinator.data["compare"]
        return compare["forskel"] if compare else None

    @property
    def extra_state_attributes(self):
        compare = self.coordinator.data["compare"]
        if not compare:
            return {}
        return {"temperatur": compare["temp"], "pris_uden": compare["uden"], "pris_med": compare["med"], "bruges": compare["brugt"]}


class RateSensor(BathEntity, SensorEntity):
    _attr_native_unit_of_measurement = "°C/h"
    _attr_suggested_display_precision = 2

    @property
    def native_value(self):
        return self.coordinator.model.heat_rate


class LossSensor(BathEntity, SensorEntity):
    """Varmetab pr. time ved 30 graders forskel til udetemperaturen."""

    _attr_native_unit_of_measurement = "°C/h"
    _attr_suggested_display_precision = 2

    @property
    def native_value(self):
        return self.coordinator.model.loss * 30
