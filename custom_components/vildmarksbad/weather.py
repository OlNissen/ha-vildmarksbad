"""Udetemperatur frem i tiden fra en vejrudsigt. Ingen HA-afhaengigheder."""
from __future__ import annotations

from bisect import bisect_right
from datetime import datetime, timedelta

FADE = timedelta(hours=12)  # saa laenge traekkes forskellen til egen foeler med


def parse(rows) -> list[tuple[datetime, float]]:
    out = []
    for row in rows or []:
        try:
            out.append((datetime.fromisoformat(row["datetime"]), float(row["temperature"])))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out)


def _raw(forecast, when: datetime) -> float:
    if when > forecast[-1][0] + timedelta(hours=1):
        # Ud over udsigten: gennemsnittet af dens sidste doegn.
        last = [t for _, t in forecast[-24:]]
        return sum(last) / len(last)
    return forecast[max(bisect_right([w for w, _ in forecast], when) - 1, 0)][1]


def outdoor_at(forecast, measured: float, now: datetime, when: datetime) -> float:
    """Ventet temperatur; egen foelers forskel til udsigten fases ud."""
    if not forecast:
        return measured
    weight = max(0.0, 1 - (when - now) / FADE)
    return _raw(forecast, when) + (measured - _raw(forecast, now)) * weight


def coldest(forecast, measured: float, now: datetime, ahead: timedelta) -> float:
    steps = int(ahead / timedelta(hours=1))
    return min([measured] + [outdoor_at(forecast, measured, now, now + timedelta(hours=h)) for h in range(1, steps + 1)])
