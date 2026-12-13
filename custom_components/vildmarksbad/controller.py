"""Raekkefoelge og sikkerhed for pumpe og varme. Ingen HA-afhaengigheder."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

START_TIMEOUT = timedelta(seconds=30)
AFTERRUN = timedelta(minutes=5)
MIN_OFF = timedelta(minutes=5)

FAULT_OVERHEAT = "overophedning"
FAULT_FLOW = "pumpe_eller_flow"


@dataclass
class Inputs:
    now: datetime
    want_heat: bool
    want_pump: bool  # cirkulation uden varme
    temp: float | None
    max_temp: float
    pump_on: bool
    heater_on: bool
    pump_ok: bool  # effekt og flow er i orden
    overheat: bool
    empty: bool = False  # badet er toemt


@dataclass
class Command:
    pump: bool
    heater: bool
    state: str


class Controller:
    def __init__(self) -> None:
        self.fault: str | None = None
        self._bad_since: datetime | None = None
        self._afterrun_until: datetime | None = None
        self._heater_off_at: datetime | None = None
        self._heating = False

    def reset(self) -> None:
        self.fault = None
        self._bad_since = None

    def _stop_heater(self, now: datetime, heater_on: bool) -> None:
        if self._heating or heater_on:
            self._heating = False
            self._heater_off_at = now
            self._afterrun_until = now + AFTERRUN

    def update(self, i: Inputs) -> Command:
        if i.empty:
            # Intet vand: sluk begge dele straks, uden efterloeb.
            self._heating = False
            self._afterrun_until = None
            self._bad_since = None
            return Command(False, False, "toemt")
        if i.overheat:
            self.fault = FAULT_OVERHEAT
        if self.fault:
            self._stop_heater(i.now, i.heater_on)
            # Uden flow maa pumpen ikke koere toer; ved overophedning koeles der efter.
            pump = self.fault == FAULT_OVERHEAT and self._running_after(i.now)
            return Command(pump, False, "fejl")

        blocked = None
        if i.want_heat:
            if i.temp is None:
                blocked = "sensor_mangler"
            elif i.temp >= i.max_temp:
                blocked = "max_temperatur"

        if i.want_heat and not blocked:
            if i.pump_on and i.pump_ok:
                self._bad_since = None
                if not self._heating and not i.heater_on:
                    if self._heater_off_at and i.now - self._heater_off_at < MIN_OFF:
                        return Command(True, False, "venter")
                self._heating = True
                return Command(True, True, "varmer")
            self._stop_heater(i.now, i.heater_on)
            self._bad_since = self._bad_since or i.now
            if i.now - self._bad_since >= START_TIMEOUT:
                self.fault = FAULT_FLOW
                return Command(False, False, "fejl")
            return Command(True, False, "starter_pumpe")

        self._bad_since = None
        self._stop_heater(i.now, i.heater_on)
        if self._running_after(i.now):
            return Command(True, False, "efterloeb")
        if i.want_pump:
            return Command(True, False, "cirkulerer")
        return Command(False, False, blocked or "venter")

    def _running_after(self, now: datetime) -> bool:
        return bool(self._afterrun_until and now < self._afterrun_until)
