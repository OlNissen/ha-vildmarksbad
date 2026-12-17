"""Maalt forbrug og pris pr. dag. Ingen HA-afhaengigheder."""
from __future__ import annotations

from datetime import date, timedelta

KEEP = timedelta(days=70)


class Usage:
    def __init__(self, days: dict | None = None, totals: dict | None = None) -> None:
        self.days: dict[str, list[float]] = dict(days or {})  # dato -> [kWh, kr]
        # Pr. aar og siden start. Dagene gemmes kun i 70 dage, aarene for evigt.
        self.totals: dict = totals or {"since": None, "years": {}}
        if not totals and self.days:  # foerste gang: tag det med, der allerede er maalt
            for key, (kwh, cost) in self.days.items():
                self._count(key, kwh, cost)

    def _count(self, day: str, kwh: float, cost: float) -> None:
        years = self.totals["years"]
        row = years.setdefault(day[:4], [0.0, 0.0])
        row[0] += kwh
        row[1] += cost
        if not self.totals["since"] or day < self.totals["since"]:
            self.totals["since"] = day

    def add(self, day: date, kwh: float, price: float | None) -> None:
        total = self.days.setdefault(day.isoformat(), [0.0, 0.0])
        cost = kwh * price if price is not None else 0.0
        total[0] += kwh
        total[1] += cost
        self._count(day.isoformat(), kwh, cost)
        oldest = (day - KEEP).isoformat()
        for key in [k for k in self.days if k < oldest]:
            del self.days[key]

    def since(self, first: date) -> tuple[float, float]:
        """(kWh, kr) fra og med en dato."""
        rows = [v for k, v in self.days.items() if k >= first.isoformat()]
        return sum(r[0] for r in rows), sum(r[1] for r in rows)

    def year(self, year: int) -> tuple[float, float]:
        row = self.totals["years"].get(str(year), [0.0, 0.0])
        return row[0], row[1]

    def total(self) -> tuple[float, float]:
        rows = self.totals["years"].values()
        return sum(r[0] for r in rows), sum(r[1] for r in rows)

    def per_year(self, today: date) -> dict | None:
        """Skoen over et helt aar ud fra tiden siden start. Kun naar der er mindst to uger."""
        since = self.totals["since"]
        if not since:
            return None
        days = (today - date.fromisoformat(since)).days + 1
        if days < 14:
            return None
        kwh, cost = self.total()
        return {"kwh": round(kwh / days * 365), "kr": round(cost / days * 365), "dage": days}

    def periods(self, today: date) -> dict[str, tuple[float, float]]:
        return {
            "today": self.since(today),
            "week": self.since(today - timedelta(days=today.weekday())),
            "month": self.since(today.replace(day=1)),
            "year": self.year(today.year),
            "total": self.total(),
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
