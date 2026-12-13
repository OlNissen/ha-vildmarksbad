"""Raekkefoelge og sikkerhed for pumpe og varme. Ingen HA-afhaengigheder."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

START_TIMEOUT = timedelta(seconds=30)
AFTERRUN = timedelta(minutes=5)
MIN_OFF = timedelta(minutes=5)
# Varmes der saa laenge uden den stigning, er foeleren eller varmen i stykker.
STALL_AFTER = timedelta(hours=2)
STALL_RISE = 0.3
# Er vandet ved varmen saa meget varmere end badet, loeber der for lidt igennem.
MAX_DELTA = 5.0

FAULT_OVERHEAT = "overophedning"
FAULT_FLOW = "pumpe_eller_flow"
FAULT_STALL = "temperaturen_stiger_ikke"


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
    second_temp: float | None = None  # foeleren i flowet ved varmen, kun sikkerhed
    check_stall: bool = True  # ikke under bad, hvor laaget er af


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
        self._rise_from: tuple[datetime, float] | None = None

    def memory(self) -> dict:
        """Det, der skal overleve en genstart."""
        until = self._afterrun_until
        return {"heating": self._heating, "afterrun": until.isoformat() if until else None}

    def restore(self, memory: dict, now: datetime) -> None:
        if memory.get("heating"):
            # HA gik ned under opvarmning: koel elementet en hel omgang.
            self._afterrun_until = now + AFTERRUN
        elif memory.get("afterrun"):
            self._afterrun_until = datetime.fromisoformat(memory["afterrun"])

    def shutdown(self, now: datetime, heater_on: bool) -> None:
        self._stop_heater(now, heater_on)

    def reset(self) -> None:
        self.fault = None
        self._bad_since = None

    def _stalled(self, now: datetime, temp: float) -> bool:
        if self._rise_from is None or temp - self._rise_from[1] >= STALL_RISE:
            self._rise_from = (now, temp)
        return now - self._rise_from[0] >= STALL_AFTER

    def _stop_heater(self, now: datetime, heater_on: bool) -> None:
        self._rise_from = None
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
            # Uden flow maa pumpen ikke koere toer; ellers koeles der efter.
            pump = self.fault != FAULT_FLOW and self._running_after(i.now)
            return Command(pump, False, "fejl")

        blocked = None
        if i.want_heat:
            if i.temp is None:
                blocked = "sensor_mangler"
            elif max(i.temp, i.second_temp or i.temp) >= i.max_temp:
                blocked = "max_temperatur"
            elif i.second_temp is not None and i.second_temp - i.temp >= MAX_DELTA:
                blocked = "max_temperatur"

        if i.want_heat and not blocked:
            if i.pump_on and i.pump_ok:
                self._bad_since = None
                if not self._heating and not i.heater_on:
                    if self._heater_off_at and i.now - self._heater_off_at < MIN_OFF:
                        return Command(True, False, "venter")
                if not i.check_stall:
                    self._rise_from = None
                elif self._stalled(i.now, i.temp):
                    self.fault = FAULT_STALL
                    self._stop_heater(i.now, True)
                    return Command(True, False, "fejl")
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
