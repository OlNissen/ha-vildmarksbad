"""Mindste pumpe- og filtertid pr. dag og pr. uge. Ingen HA-afhaengigheder.

Tid, hvor pumpen alligevel koerer, taeller med. Resten laegges i de billigste kvarterer.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta


def measuring_hours(local_start: datetime, hours: float, every: float, minutes: float) -> float:
    """Hvor meget af et kvarter, maalekoerslerne allerede daekker."""
    if every <= 0:
        return 0.0
    begin = local_start.hour * 60 + local_start.minute
    end = begin + hours * 60
    covered = 0.0
    run = 0.0
    while run < 24 * 60:
        covered += max(0.0, min(end, run + minutes) - max(begin, run))
        run += every * 60
    return covered / 60


def plan_filter(
    prices: list[float],
    hours: list[float],  # kvarterets laengde
    days: list[date],  # lokal dato for hvert kvarter
    busy: list[float],  # timer, pumpen alligevel koerer i kvarteret
    done: dict[date, float],  # timer, pumpen har koert
    day_min: float,
    week_min: float,
) -> list[bool]:
    """Hvilke kvarterer pumpen ekstra skal koere. Det foerste kvarter er nu."""
    count = len(prices)
    extra = [False] * count
    if not count:
        return extra

    def fill(indexes: list[int], need: float) -> None:
        # Billigst foerst; ved samme pris tidligst, saa en igangvaerende koersel fortsaetter.
        for i in sorted(indexes, key=lambda i: (prices[i], i)):
            if need <= 1e-6:
                return
            gain = hours[i] - busy[i]
            if extra[i] or gain <= 1e-6:
                continue
            extra[i] = True
            need -= gain

    # Den sidste dag i horisonten er kun delvist med og planlaegges senere.
    for day in sorted(set(days)):
        indexes = [i for i in range(count) if days[i] == day]
        if day == days[-1] and day != days[0] and sum(hours[i] for i in indexes) < 23:
            continue
        fill(indexes, day_min - done.get(day, 0.0) - sum(busy[i] for i in indexes))

    # Ugen loeber mandag til soendag.
    today = days[0]
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    indexes = [i for i in range(count) if days[i] <= sunday]
    ran = sum(value for day, value in done.items() if monday <= day <= sunday)
    planned = sum(hours[i] if extra[i] else busy[i] for i in indexes)
    fill(indexes, week_min - ran - planned)
    return extra
