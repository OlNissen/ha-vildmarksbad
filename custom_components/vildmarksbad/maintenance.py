"""Vandpleje: maalinger, bade og hvornaar hver opgave skal goeres. Ingen HA-afhaengigheder."""
from __future__ import annotations

from datetime import date, datetime, timedelta

# noegle: (dansk, engelsk)
TASKS = {
    "water_test": ("Mål vandet", "Test the water"),
    "filter_clean": ("Rens filteret", "Clean the filter"),
    "water_partial": ("Skift noget af vandet", "Replace some of the water"),
    "water_change": ("Skift vandet", "Change the water"),
}

# noegle: (min, max, trin, enhed, slaaet til fra start, navn, laveste gode, hoejeste gode)
MEASUREMENTS = {
    "ph": (6.0, 9.0, 0.1, None, True, "pH", 7.0, 7.6),
    "chlorine": (0, 20, 0.1, "mg/L", True, "Frit klor", 1.0, 5.0),
    "total_chlorine": (0, 20, 0.1, "mg/L", False, "Total klor", 1.0, 6.0),
    "alkalinity": (0, 300, 10, "mg/L", False, "Alkalinitet", 80, 120),
    "hardness": (0, 1000, 10, "mg/L", False, "Hårdhed", 100, 300),
    "cyanuric": (0, 300, 10, "mg/L", False, "Cyanursyre", 0, 100),
    "bromine": (0, 20, 0.1, "mg/L", False, "Brom", 3.0, 5.0),
}

# Midler, der haeldes i: noegle: (hoejeste, trin, enhed, navn)
ADDITIONS = {
    "add_chlorine": (500, 1, "g", "klorgranulat"),
    "add_tablets": (20, 1, "stk", "klortabletter"),
    "add_shock": (500, 1, "g", "chokklor"),
    "add_ph_minus": (500, 1, "g", "pH-minus"),
    "add_ph_plus": (500, 1, "g", "pH-plus"),
}

PARTIAL_SHARE = 0.25  # et delvist skift regnes som en fjerdedel
LOG_LENGTH = 200


class Care:
    """Husker, hvad der er gjort, maalt og badet. Gemmes som en dict."""

    def __init__(self, data: dict | None, today: date) -> None:
        data = data or {}
        # Nyt regnes som gjort i dag, saa der ikke paamindes om alt paa en gang.
        self.done = {key: data.get("done", {}).get(key, today.isoformat()) for key in TASKS}
        self.person_baths = float(data.get("person_baths", 0))  # siden sidste hele skift
        self.partial_baths = float(data.get("partial_baths", 0))  # siden sidste skift, ogsaa delvist
        self.filter_baths = int(data.get("filter_baths", 0))
        self.bathers = int(data.get("bathers", 2))  # antal i det seneste bad
        self.last_bath: str | None = data.get("last_bath")
        self.log: list[dict] = list(data.get("log", []))
        self.notified: list[str] = list(data.get("notified", []))

    def memory(self) -> dict:
        return dict(vars(self))

    def bath(self, now: datetime) -> None:
        self.bathers = 2
        self.person_baths += self.bathers
        self.partial_baths += self.bathers
        self.filter_baths += 1
        self.last_bath = now.isoformat()

    def set_bathers(self, count: int) -> None:
        """Ret antallet i det seneste bad; 0 betyder, at ingen var i."""
        if not self.last_bath:
            return
        delta = count - self.bathers
        self.person_baths = max(0.0, self.person_baths + delta)
        self.partial_baths = max(0.0, self.partial_baths + delta)
        self.filter_baths = max(0, self.filter_baths + bool(count) - bool(self.bathers))
        self.bathers = count

    def complete(self, task: str, today: date) -> None:
        self.done[task] = today.isoformat()
        if task in self.notified:
            self.notified.remove(task)
        if task == "filter_clean":
            self.filter_baths = 0
        elif task == "water_partial":
            self.partial_baths = 0
            self.person_baths *= 1 - PARTIAL_SHARE
            age = (today - date.fromisoformat(self.done["water_change"])).days
            younger = today - timedelta(days=round(age * (1 - PARTIAL_SHARE)))
            self.done["water_change"] = younger.isoformat()
        elif task == "water_change":
            self.person_baths = self.partial_baths = 0
            self.done["water_partial"] = today.isoformat()

    def measure(self, values: dict[str, float], today: date) -> bool:
        if not values:
            return False
        self.log = (self.log + [{"dato": today.isoformat(), **values}])[-LOG_LENGTH:]
        if "ph" in values or "chlorine" in values or "bromine" in values:
            self.complete("water_test", today)
        return True

    def latest(self) -> dict[str, float]:
        """Seneste maaling af hver ting."""
        return self._merged("")

    def current(self) -> dict[str, float]:
        """Seneste maalinger af det vand, der er i nu."""
        return self._merged(self.done["water_change"])

    def _merged(self, since: str) -> dict[str, float]:
        out: dict[str, float] = {}
        for row in self.log:
            if row["dato"] >= since:
                out.update({key: value for key, value in row.items() if key in MEASUREMENTS})
        return out

    def advice(self, enabled: set[str]) -> list[str]:
        out = []
        values = self.current()
        for key, value in values.items():
            *_, name, low, high = MEASUREMENTS[key]
            if key in enabled and value < low:
                out.append(f"{name} {value:g} er for lav (bør være {low:g}–{high:g})")
            elif key in enabled and value > high:
                out.append(f"{name} {value:g} er for høj (bør være {low:g}–{high:g})")
        if {"chlorine", "total_chlorine"} <= enabled & values.keys():
            if values["total_chlorine"] - values["chlorine"] > 1:
                out.append("Meget bundet klor: chokbehandl eller skift noget af vandet")
        return out

    def _too_much_stabilizer(self) -> bool:
        return self.current().get("cyanuric", 0) > MEASUREMENTS["cyanuric"][7]

    def wear(self, settings: dict, today: date) -> int:
        """Hvor brugt vandet er, i procent af graensen for et helt skift."""
        shares = [1.0 if self._too_much_stabilizer() else 0.0]
        if settings["water_change_baths"]:
            shares.append(self.person_baths / settings["water_change_baths"])
        if settings["water_change_days"]:
            age = (today - date.fromisoformat(self.done["water_change"])).days
            shares.append(age / settings["water_change_days"])
        return round(min(max(shares), 2.0) * 100)

    def due(self, settings: dict, today: date) -> dict[str, date | None]:
        """Naeste dato pr. opgave; None, naar der ingen dato er."""

        def after(task: str, days: float) -> date | None:
            return date.fromisoformat(self.done[task]) + timedelta(days=int(days)) if days else None

        def earliest(*dates: date | None) -> date | None:
            return min((d for d in dates if d), default=None)

        test = after("water_test", settings["water_test_days"])
        if test and self.last_bath and self.bathers:
            bathed = date.fromisoformat(self.last_bath[:10])
            if bathed >= date.fromisoformat(self.done["water_test"]):
                test = min(test, bathed + timedelta(days=1))
        filter_now = settings["filter_clean_baths"] and self.filter_baths >= settings["filter_clean_baths"]
        partial_now = settings["partial_baths"] and self.partial_baths >= settings["partial_baths"]
        change_now = self._too_much_stabilizer() or (
            settings["water_change_baths"] and self.person_baths >= settings["water_change_baths"]
        )
        return {
            "water_test": test,
            "filter_clean": earliest(
                after("filter_clean", settings["filter_clean_days"]), today if filter_now else None
            ),
            "water_partial": today if partial_now else None,
            "water_change": earliest(
                after("water_change", settings["water_change_days"]), today if change_now else None
            ),
        }


def overdue(due: dict[str, date | None], today: date) -> list[str]:
    late = [key for key, when in due.items() if when and when <= today]
    # Skal alt vandet skiftes, giver det ingen mening ogsaa at skifte noget af det.
    if "water_change" in late and "water_partial" in late:
        late.remove("water_partial")
    return late
