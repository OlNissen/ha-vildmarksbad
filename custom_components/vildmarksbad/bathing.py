"""Skoenner ud fra temperaturen, hvornaar laaget er lagt paa igen. Ingen HA-afhaengigheder.

Med aabent laag falder temperaturen; naar den stiger igen fra bunden, er laaget paa.
"""
from __future__ import annotations

from datetime import datetime, timedelta

MIN_TIME = timedelta(minutes=30)  # kortere bade stoppes ikke automatisk
DROP = 0.5  # saa meget skal den vaere faldet, foer laaget regnes for taget af
RISE = 0.5  # saa meget skal den vaere steget fra bunden igen
SINCE_LOW = timedelta(minutes=20)


class LidGuess:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._first: tuple[datetime, float] | None = None
        self._low: tuple[datetime, float] | None = None

    def closed(self, now: datetime, temp: float) -> bool:
        """Kaldes kun med paalidelige maalinger (pumpen har koert et stykke tid)."""
        if self._first is None:
            self._first = self._low = (now, temp)
        if temp < self._low[1]:
            self._low = (now, temp)
        return (
            now - self._first[0] >= MIN_TIME
            and self._first[1] - self._low[1] >= DROP - 1e-6
            and temp - self._low[1] >= RISE - 1e-6
            and now - self._low[0] >= SINCE_LOW
        )
