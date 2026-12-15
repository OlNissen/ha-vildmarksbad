"""Gemmer prisprognosen og sammenligner den med de rigtige priser, naar dagen kommer."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from statistics import mean

from .prices import _rows

KEEP = 21  # dage
NIGHT = range(0, 6)


def _by_day(items, estimated, local) -> dict[str, dict[int, float]]:
    days: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for start, _, price, _ in _rows(items, estimated):
        when = local(start)
        days[when.date().isoformat()][when.hour].append(price)
    return {d: {h: mean(v) for h, v in hours.items()} for d, hours in days.items()}


class ForecastLog:
    def __init__(self, saved: dict | None = None) -> None:
        self.days: dict[str, dict] = dict(saved or {})

    def record(self, attributes: dict, today: date, local) -> bool:
        """Tager de nyeste prognoser og de rigtige priser med. True, hvis noget er aendret."""
        known = _by_day(
            list(attributes.get("raw_today") or []) + list(attributes.get("raw_tomorrow") or []),
            False, local,
        )
        forecast = _by_day(attributes.get("forecast"), True, local)
        before = repr(self.days)
        for day, hours in known.items():
            if len(hours) == 24 and "a" not in self.days.get(day, {}):
                self.days.setdefault(day, {})["a"] = [round(hours[h], 3) for h in range(24)]
        for day, hours in forecast.items():
            entry = self.days.setdefault(day, {})
            if "a" not in entry and len(hours) == 24 and day not in known:
                entry["f"] = [round(hours[h], 3) for h in range(24)]  # den nyeste gaelder
        for day in sorted(self.days)[:-KEEP]:
            del self.days[day]
        return repr(self.days) != before

    def report(self) -> dict | None:
        pairs = [
            (day, e["f"], e["a"]) for day, e in sorted(self.days.items()) if "f" in e and "a" in e
        ]
        if not pairs:
            return None
        errors = [f - a for _, fs, a_ in pairs for f, a in zip(fs, a_)]
        night = [fs[h] - a_[h] for _, fs, a_ in pairs for h in NIGHT]
        return {
            "dage": len(pairs),
            "bias": round(mean(errors), 3),
            "fejl": round(mean(abs(e) for e in errors), 3),
            "bias_nat": round(mean(night), 3),
            "dage_liste": [
                {"dato": day, "prognose": round(mean(fs), 2), "rigtig": round(mean(a_), 2)}
                for day, fs, a_ in pairs[-7:]
            ],
        }
