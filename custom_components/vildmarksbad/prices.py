"""Priser fra Energi Data Service (hour/price) eller Nord Pool (start/end/value)."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

FORECAST_MARKUP = 0.05  # kendte priser foretraekkes frem for prognoser


def _time(value) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.astimezone(timezone.utc)


def _rows(items, estimated: bool):
    rows = []
    for item in items or []:
        start = item.get("hour", item.get("start"))
        price = item.get("price", item.get("value"))
        if start is None or not isinstance(price, (int, float)):
            continue
        end = item.get("end")
        rows.append((_time(start), _time(end) if end else None, float(price), estimated))
    rows.sort(key=lambda r: r[0])
    out = []
    for i, (start, end, price, est) in enumerate(rows):
        if end is None:
            following = rows[i + 1][0] if i + 1 < len(rows) else None
            end = start + timedelta(hours=1)
            if following and following < end:
                end = following
        out.append((start, end, price, est))
    return out


class PriceTable:
    def __init__(self, attributes: dict) -> None:
        self.known = _rows(
            list(attributes.get("raw_today") or []) + list(attributes.get("raw_tomorrow") or []),
            False,
        )
        self.forecast = [
            (s, e, p + FORECAST_MARKUP, True)
            for s, e, p, _ in _rows(attributes.get("forecast"), True)
        ]
        by_hour = defaultdict(list)
        for start, _, price, _ in self.known:
            by_hour[start.hour].append(price)
        self._hourly = {h: sum(v) / len(v) for h, v in by_hour.items()}
        all_known = [r[2] for r in self.known]
        self._mean = sum(all_known) / len(all_known) if all_known else None

    def __bool__(self) -> bool:
        return self._mean is not None

    def at(self, when: datetime) -> tuple[float, bool]:
        """(pris, er_den_et_skoen) for et tidspunkt."""
        for rows in (self.known, self.forecast):
            for start, end, price, estimated in rows:
                if start <= when < end:
                    return price, estimated
        return self._hourly.get(when.astimezone(timezone.utc).hour, self._mean), True
