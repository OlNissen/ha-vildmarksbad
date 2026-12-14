"""Laegger opvarmningen i de billigste kvarterer foer hvert bad. Ingen HA-afhaengigheder.

Alle tidspunkter skal vaere i UTC.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import exp

SLOT = timedelta(minutes=15)
TOLERANCE = 0.3  # saa meget under maalet regnes stadig for varmt
OVERSHOOT = 1.0  # saa meget maa der forvarmes over maalet


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime
    price: float
    estimated: bool = False

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600


@dataclass(frozen=True)
class Session:
    start: datetime  # vandet skal vaere varmt her
    end: datetime
    target: float


@dataclass
class Plan:
    slots: list[Slot]
    heat: list[bool]
    temps: list[float]  # ventet temperatur ved slutningen af hvert kvarter
    ceilings: list[float]
    energy_kwh: float = 0.0
    cost: float = 0.0
    shortfalls: list[tuple[datetime, float, float]] = field(default_factory=list)
    used: list[float] = field(default_factory=list)  # kWh pr. kvarter

    @property
    def heat_now(self) -> bool:
        return bool(self.heat) and self.heat[0]

    @property
    def next_heat(self) -> datetime | None:
        return next((s.start for s, h in zip(self.slots, self.heat) if h), None)

    def temp_at(self, when: datetime) -> float | None:
        return next((t for s, t in zip(self.slots, self.temps) if s.end >= when), None)

    def blocks(self) -> list[dict]:
        """Sammenhaengende varmeperioder."""
        out: list[dict] = []
        for slot, heating in zip(self.slots, self.heat):
            if not heating:
                continue
            if out and out[-1]["end"] == slot.start:
                out[-1]["end"] = slot.end
                out[-1]["_prices"].append(slot.price)
            else:
                out.append({"start": slot.start, "end": slot.end, "_prices": [slot.price]})
        for block in out:
            prices = block.pop("_prices")
            block["price"] = round(sum(prices) / len(prices), 3)
        return out


def make_slots(now: datetime, horizon: timedelta, price_at) -> list[Slot]:
    """Kvarterer fra nu; det foerste er resten af det igangvaerende."""
    boundary = now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0)
    slots, start = [], now
    while boundary < now + horizon:
        boundary += SLOT
        price, estimated = price_at(start)
        slots.append(Slot(start, boundary, price, estimated))
        start = boundary
    return slots


def cheap_limit(slots: list[Slot], hours: float = 15.0, share: float = 0.8) -> float | None:
    """Hoejeste pris, der er ekstra billig: snittet af de billigste timer, og klart under ugens snit."""
    if not slots:
        return None
    cheapest, counted, total = sorted(slots, key=lambda s: s.price), 0.0, 0.0
    for slot in cheapest:
        take = min(slot.hours, hours - counted)
        counted += take
        total += take * slot.price
        if counted >= hours - 1e-9:
            break
    mean = sum(s.price * s.hours for s in slots) / sum(s.hours for s in slots)
    return min(total / counted, mean - (1 - share) * abs(mean))


COOL_MARGIN = 0.8  # regn med lidt langsommere nedkoeling, end modellen siger


def _out(outdoor: float | list[float], i: int) -> float:
    return outdoor[i] if isinstance(outdoor, list) else outdoor


def plan(
    slots: list[Slot],
    temp: float,
    outdoor: float | list[float],  # evt. en udetemperatur pr. kvarter
    sessions: list[Session],
    min_temp: float,
    max_temp: float,
    heat_rate: float,  # grader pr. time med varme, foer tab
    loss: float,  # andel af forskellen til udetemperaturen, der tabes pr. time
    power_kw: float,
    ceiling: float | None = None,  # fast loft: forvarm saa meget, det kan betale sig
    store: float | None = None,  # hoejere loft, hvor der maa gemmes varme (om natten)
    night: list[bool] | None = None,  # hvilke kvarterer det er
) -> Plan:
    n = len(slots)
    required, ceilings = [], []
    for slot in slots:
        active = [s.target for s in sessions if s.start <= slot.end <= s.end]
        required.append(max([min_temp, *active]))
        upcoming = [s for s in sessions if s.end >= slot.end]
        aim = min(upcoming, key=lambda s: s.start).target if upcoming else min_temp
        top = max(aim, min_temp) + OVERSHOOT if ceiling is None else ceiling
        top = min(max_temp, top)
        if store and night and night[len(ceilings)]:
            limit = store
            after = [x for x in sessions if x.end >= slot.end]
            if after:
                # Ikke varmere, end at vandet er nede paa badetemperaturen igen til badet.
                bath = min(after, key=lambda x: x.start)
                hours = max(0.0, (bath.start - slot.end).total_seconds() / 3600)
                drop = max(0.0, loss * (bath.target - _out(outdoor, len(ceilings)))) * COOL_MARGIN
                limit = min(limit, bath.target + drop * hours)
            else:
                # Uden et planlagt bad gemmes der aldrig over badevarme.
                limit = min(limit, max_temp)
            top = max(top, limit)
        ceilings.append(top)

    heat = [False] * n

    def step(value: float, i: int) -> tuple[float, float]:
        hours = slots[i].hours
        value -= loss * (value - _out(outdoor, i)) * hours
        gain = 0.0
        if heat[i]:
            gain = max(0.0, min(heat_rate * hours, ceilings[i] - value))
        return value + gain, gain

    def simulate(upto: int) -> list[float]:
        value, out = temp, []
        for i in range(upto):
            value = step(value, i)[0]
            out.append(value)
        return out

    hopeless: set[int] = set()
    while True:
        temps = simulate(n)
        miss = next(
            (i for i in range(n) if temps[i] < required[i] - TOLERANCE and i not in hopeless),
            None,
        )
        if miss is None:
            break
        # Varme foer et punkt, hvor vandet allerede er paa loftet, gaar tabt.
        first = 0
        for i in range(miss - 1, -1, -1):
            if temps[i] >= max(ceilings[i], store or 0) - 1e-6:
                first = i + 1
                break
        # Pris pr. grad, der stadig er i vandet, naar den skal bruges.
        candidates = sorted(
            (i for i in range(first, miss + 1) if not heat[i]),
            key=lambda i: (
                slots[i].price
                * exp(loss * (slots[miss].end - slots[i].end).total_seconds() / 3600),
                -i,
            ),
        )
        for i in candidates:
            heat[i] = True
            if simulate(miss + 1)[miss] > temps[miss] + 1e-6:
                break
            heat[i] = False
        else:
            hopeless.add(miss)

    result = Plan(slots, heat, [], ceilings)
    value = temp
    for i, slot in enumerate(slots):
        value, gain = step(value, i)
        result.temps.append(value)
        energy = gain / heat_rate * power_kw
        result.used.append(energy)
        result.energy_kwh += energy
        result.cost += energy * slot.price
    for session in sessions:
        expected = result.temp_at(session.start)
        if expected is not None and expected < session.target - TOLERANCE:
            result.shortfalls.append((session.start, expected, session.target))
    return result


def thermostat(
    slots: list[Slot],
    temp: float,
    outdoor: float | list[float],  # evt. en udetemperatur pr. kvarter
    target: float,
    allowed: list[bool],
    heating: bool,
    heat_rate: float,
    loss: float,
    power_kw: float,
) -> Plan:
    """Hold maaltemperaturen i de kvarterer, hvor der maa varmes (Bade, Eco, Frostsikker)."""
    result = Plan(slots, [], [], [target] * len(slots))
    value, on = temp, heating
    for i, (slot, may_heat) in enumerate(zip(slots, allowed)):
        # Start lidt under maalet, og bliv ved til det er naaet.
        on = may_heat and (value < target - TOLERANCE or (on and value < target))
        value -= loss * (value - _out(outdoor, i)) * slot.hours
        gain = max(0.0, min(heat_rate * slot.hours, target - value)) if on else 0.0
        value += gain
        result.heat.append(on)
        result.temps.append(value)
        energy = gain / heat_rate * power_kw
        result.used.append(energy)
        result.energy_kwh += energy
        result.cost += energy * slot.price
    return result


def earliest_ready(
    slots: list[Slot],
    temp: float,
    outdoor: float | list[float],  # evt. en udetemperatur pr. kvarter
    target: float,
    heat_rate: float,
    loss: float,
    power_kw: float,
) -> tuple[datetime, float] | None:
    """Hvornaar badet tidligst kan vaere varmt, hvis der varmes fra nu, og hvad det koster."""
    if not slots:
        return None
    goal = target - TOLERANCE
    if temp >= goal:
        return slots[0].start, 0.0
    value, cost = temp, 0.0
    for i, slot in enumerate(slots):
        step = (heat_rate - loss * (value - _out(outdoor, i))) * slot.hours
        if step <= 0:
            return None
        share = min(1.0, (goal - value) / step)
        cost += share * slot.hours * power_kw * slot.price
        value += share * step
        if share < 1.0 or value >= goal - 1e-9:
            return slot.start + (slot.end - slot.start) * share, cost
    return None
