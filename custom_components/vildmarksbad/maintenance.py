"""Vedligehold: hvornaar skal hver opgave goeres igen. Ingen HA-afhaengigheder."""
from __future__ import annotations

from datetime import date, timedelta

# noegle: (dage mellem hver gang, dansk, engelsk)
TASKS = {
    "water_test": (3, "Tjek klor og pH", "Check chlorine and pH"),
    "filter_clean": (14, "Rens filteret", "Clean the filter"),
    "water_change": (90, "Skift vandet", "Change the water"),
}


def due_dates(done: dict[str, str], intervals: dict[str, float]) -> dict[str, date | None]:
    """Naeste dato pr. opgave; None, naar opgaven er slaaet fra (0 dage)."""
    out = {}
    for key in TASKS:
        days = int(intervals.get(key) or 0)
        out[key] = date.fromisoformat(done[key]) + timedelta(days=days) if days and key in done else None
    return out


def overdue(due: dict[str, date | None], today: date) -> list[str]:
    return [key for key, when in due.items() if when and when <= today]
