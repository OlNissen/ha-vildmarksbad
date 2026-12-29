"""Laerer opvarmningshastighed og varmetab af maalingerne."""
from __future__ import annotations

from datetime import datetime, timedelta

RATE_LIMITS = (0.3, 4.0)  # grader pr. time
LOSS_LIMITS = (0.001, 0.08)  # pr. time
WEIGHT = 0.3  # ny maalings vaegt
# Varmetab i W pr. grad med laag paa, maalt ved at holde badet varmt et doegn.
DEFAULT_UA = 6.2
LID_RATIO = 1.6  # saa meget hurtigere afkoling end normalt tyder paa et laag, der er af
LID_SKIP = 2  # vinduer i traek, der ikke laeres af; derefter er det nye normalen
LID_SURE = 3.0  # saa hurtigt koeler intet bad med laag paa: det laeres der aldrig af
MODEL_VERSION = 3  # haev, naar et gemt varmetab skal kasseres


def _blend(old: float, new: float, limits: tuple[float, float]) -> float:
    new = min(limits[1], max(limits[0], new))
    return old + WEIGHT * (new - old)


class ThermalModel:
    def __init__(self, heat_rate: float, loss: float) -> None:
        self.heat_rate = heat_rate
        self.loss = loss
        self._anchor: tuple[datetime, float, bool] | None = None
        self.last_ratio: float | None = None  # seneste afkoling i forhold til normalen
        self._high = 0

    @classmethod
    def from_specs(cls, litres: float, watts: float, ua: float = DEFAULT_UA) -> ThermalModel:
        capacity = litres * 1.163  # Wh pr. grad
        return cls(watts / capacity, ua / capacity)

    def forget(self) -> None:
        """Glem den igangvaerende maaling, fx naar laaget er af."""
        self._anchor = None

    def observe(
        self, now: datetime, temp: float | None, outdoor: float, heating: bool
    ) -> bool:
        """temp: foeleren i badet, saa den gaelder ogsaa, naar pumpen staar."""
        self.last_ratio = None
        if self._anchor and self._anchor[2] != heating:
            self._anchor = None
        if temp is None:
            return False
        if self._anchor is None:
            self._anchor = (now, temp, heating)
            return False
        start, start_temp, _ = self._anchor
        elapsed = now - start
        if elapsed < timedelta(hours=1 if heating else 6):
            return False
        hours = elapsed.total_seconds() / 3600
        above = (start_temp + temp) / 2 - outdoor
        self._anchor = (now, temp, heating)
        if heating:
            self.heat_rate = _blend(
                self.heat_rate, (temp - start_temp) / hours + self.loss * above, RATE_LIMITS
            )
            return True
        if above < 10 or start_temp - temp < 0.5:
            return False
        measured = (start_temp - temp) / hours / above
        self.last_ratio = measured / self.loss
        if self.last_ratio >= LID_SURE:
            return True  # laaget er af, uanset hvor laenge det varer
        if self.last_ratio > LID_RATIO and self._high < LID_SKIP:
            self._high += 1  # formentlig laaget af: det maa ikke blive det nye normale
            return True
        self._high = 0
        self.loss = _blend(self.loss, measured, LOSS_LIMITS)
        return True
