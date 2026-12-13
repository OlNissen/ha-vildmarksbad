"""Maalt forbrug og pris pr. dag. Ingen HA-afhaengigheder."""
from __future__ import annotations

from datetime import date, timedelta

KEEP = timedelta(days=70)


class Usage:
    def __init__(self, days: dict | None = None) -> None:
        self.days: dict[str, list[float]] = dict(days or {})  # dato -> [kWh, kr]

    def add(self, day: date, kwh: float, price: float | None) -> None:
        total = self.days.setdefault(day.isoformat(), [0.0, 0.0])
        total[0] += kwh
        total[1] += kwh * price if price is not None else 0.0
        oldest = (day - KEEP).isoformat()
        for key in [k for k in self.days if k < oldest]:
            del self.days[key]

    def since(self, first: date) -> tuple[float, float]:
        """(kWh, kr) fra og med en dato."""
        rows = [v for k, v in self.days.items() if k >= first.isoformat()]
        return sum(r[0] for r in rows), sum(r[1] for r in rows)

    def periods(self, today: date) -> dict[str, tuple[float, float]]:
        return {
            "today": self.since(today),
            "week": self.since(today - timedelta(days=today.weekday())),
            "month": self.since(today.replace(day=1)),
        }

    def history(self) -> list[dict]:
        return [
            {"dato": k, "kwh": round(v[0], 2), "kr": round(v[1], 2)}
            for k, v in sorted(self.days.items())[-31:]
        ]


def forecast_days(rows) -> list[dict]:
    """Samler (dato, timer, kWh, kr, prisen er et skoen) til en raekke pr. dag."""
    days: dict[date, list] = {}
    for day, hours, kwh, cost, estimated in rows:
        total = days.setdefault(day, [0.0, 0.0, 0.0, False])
        total[0] += hours
        total[1] += kwh
        total[2] += cost
        total[3] = total[3] or (estimated and kwh > 0)
    ordered = sorted(days.items())
    if len(ordered) > 1 and ordered[-1][1][0] < 23:  # sidste dag er kun delvist med
        ordered = ordered[:-1]
    return [
        {"dato": d.isoformat(), "kwh": round(v[1], 2), "kr": round(v[2], 2), "skoen": v[3]}
        for d, v in ordered
    ]
