"""Samler maalinger, laegger planen og styrer relaeerne."""
from __future__ import annotations

import asyncio
import logging
from copy import deepcopy
from datetime import date, datetime, time, timedelta

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .forecastlog import ForecastLog
from . import const as c
from .bathing import LidGuess
from .controller import Controller, Inputs
from .maintenance import ADDITIONS, MEASUREMENTS, TASKS, Care, overdue
from .filterplan import measuring_hours, plan_filter
from .planner import (
    cheap_limit,
    TOLERANCE,
    Plan,
    Session,
    earliest_ready,
    make_slots,
    plan,
    thermostat,
)
from .prices import PriceTable
from .thermal import MODEL_VERSION, ThermalModel
from .usage import Usage, forecast_days
from .weather import coldest, outdoor_at, parse

_LOGGER = logging.getLogger(__name__)

HORIZON = timedelta(days=7)
REPLAN = timedelta(minutes=5)
FROST_OUTDOOR = 1.0
# (koldere end, timer mellem koerslerne): jo koldere ude, jo oftere koerer pumpen
FROST_STEPS = ((-8.0, 0.5), (-3.0, 1.0), (FROST_OUTDOOR, 2.0))
FROST_AHEAD = timedelta(hours=6)  # frost paa vej: saa langt frem ses der
WEATHER_EVERY = timedelta(minutes=30)
NIGHT_FROM, NIGHT_TO = 22, 6  # her maa der gemmes varme
RELAY_NEAR = 10.0  # "varm" saa mange grader under graensen; en ny besked foerst efter det
BOX_WARM, BOX_COLD = 15.0, 8.0  # kassen med roerene: ingen frostkoersler / koer med det samme
HOT_WARN, HOT_CLEAR = 41.2, 40.8  # advarsel over 41 grader; lidt luft, saa den ikke bipper i ring
LID_WARN, LID_CLEAR = 1.6, 1.3  # afkoling i forhold til normalen: besked / alt godt igen
READY_WINDOW = timedelta(hours=3)  # saa tidligt maa "badet er klar" komme foer et bad
LATE_AT = timedelta(hours=1)  # saa tidligt advares der om et bad, der ikke naas
COLD_WATER = 20.0  # koldere vand i badet giver mindre at tage af: et trin oftere
PIPE_WARM, PIPE_COLD = 20.0, 10.0  # maalt i roerene efter stilstand: sjaeldnere / oftere
PIPE_DANGER = 8.0  # saa koldt i roerene starter pumpen med det samme
STILL = timedelta(minutes=30)  # saa laenge skal vandet have staaet, foer maalingen taeller
FLUSH = timedelta(minutes=3)  # mindste koersel, foer roerene kan vaere skyllet igennem
SAME_TEMP = 0.5  # saa taet paa badets temperatur er alt vandet skiftet ud


def frost_every(outdoor: float, water: float | None) -> float:
    """Timer mellem frostkoerslerne. 0 = ingen frostsikring noedvendig."""
    for step, (below, hours) in enumerate(FROST_STEPS):
        if outdoor < below:
            if water is None or water < COLD_WATER:
                return FROST_STEPS[max(step - 1, 0)][1]
            return hours
    return 0.0


class Coordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=c.DOMAIN,
            update_interval=timedelta(seconds=30),
        )
        self.conf = {**entry.data, **entry.options}
        self.settings = deepcopy(c.DEFAULT_SETTINGS)
        self.model = ThermalModel.from_specs(self.conf[c.CONF_LITRES], self.conf[c.CONF_WATTS])
        self.controller = Controller()
        self._lid = LidGuess()
        self.care = Care(None, date.min)
        self.entered: dict[str, float] = {}  # indtastede maalinger, der ikke er gemt endnu
        self._cheap: dict = {"active": False, "limit": None, "price": None}
        self._bath_heat = False  # lige trykket: varm helt op til maalet
        self._store: Store = Store(hass, 1, f"{c.DOMAIN}.{entry.entry_id}")
        self._lock = asyncio.Lock()
        self._plan: Plan | None = None
        self._planned_at: datetime | None = None
        self._ready: tuple[datetime, float] | None = None
        self._want_heat = False
        self._outdoor = 5.0
        self._relay_alarm = False
        self._relay_max: tuple[date, float] | None = None
        self._compare: dict | None = None  # prisen med og uden overtemperatur
        self._hot_alarm = False
        self._box: float | None = None  # temperaturen i kassen med roerene
        self._cold = 5.0  # koldeste ude: nu eller i de naeste timer
        self._weather: list[tuple[datetime, float]] = []
        self._weather_at: datetime | None = None
        self._frost_every = 0.0
        self._pipe_temp: float | None = None  # sidste maaling i roerene efter stilstand
        self._pump_since: tuple[bool, datetime] | None = None  # pumpens tilstand og siden hvornaar
        self._frost_done: tuple | None = None  # vinduet, der allerede er skyllet igennem
        self._last_run: datetime | None = None  # sidst pumpen havde koert laenge nok til at taelle
        self._releasing = False
        self._runtime: dict[str, float] = {}  # timer med pumpe pr. lokal dato
        self._last_tick: datetime | None = None
        self._unsaved = 0.0
        self.usage = Usage()
        self.forecast_log = ForecastLog()
        self._power: tuple[datetime, float] | None = None  # sidste maaling i kW
        self._unsaved_usage = 0.0
        self._pump_kw = 0.03
        self._filter: list[tuple[datetime, datetime]] = []
        self._filter_now = False
        self._stopped = False
        self._prices_missing = False

    async def async_setup(self) -> None:
        saved = await self._store.async_load() or {}
        self.settings.update(saved.get("settings", {}))
        # Aendres vandmaengde eller varmelegeme, gaelder de laerte tal ikke laengere.
        if saved.get("specs", self._specs()) == self._specs():
            self.model.heat_rate = saved.get("heat_rate", self.model.heat_rate)
            if saved.get("model") == MODEL_VERSION:
                self.model.loss = saved.get("loss", self.model.loss)
        self.controller.fault = saved.get("fault")
        self.controller.restore(saved.get("control", {}), dt_util.utcnow())
        self._runtime = saved.get("runtime", {})
        self.usage = Usage(saved.get("usage"), saved.get("usage_totals"))
        self.forecast_log = ForecastLog(saved.get("forecast_log"))
        self.care = Care(saved.get("care"), self._today())
        watched = [
            self.conf[key]
            for key in (
                c.CONF_HEATER, c.CONF_PUMP, c.CONF_PUMP_POWER, c.CONF_FLOW, c.CONF_PRICE,
                c.CONF_SECOND_TEMP,
            )
            if self.conf.get(key)
        ] + list(self.conf.get(c.CONF_OVERHEAT) or [])
        entry = self.config_entry
        entry.async_on_unload(async_track_state_change_event(self.hass, watched, self._changed))
        entry.async_on_unload(
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self.async_shutdown_heater)
        )

    @callback
    def _changed(self, event: Event) -> None:
        # Uden forsinkelse: et tabt flow skal slukke varmen med det samme.
        self.hass.async_create_task(self.async_refresh())

    async def _save(self) -> None:
        await self._store.async_save(
            {
                "settings": self.settings,
                "specs": self._specs(),
                "model": MODEL_VERSION,
                "heat_rate": self.model.heat_rate,
                "loss": self.model.loss,
                "fault": self.controller.fault,
                "control": self.controller.memory(),
                "runtime": self._runtime,
                "usage": self.usage.days,
                "usage_totals": self.usage.totals,
                "forecast_log": self.forecast_log.days,
                "care": self.care.memory(),
            }
        )

    def _specs(self) -> list:
        return [self.conf[c.CONF_LITRES], self.conf[c.CONF_WATTS]]

    async def async_set(self, key: str, value) -> None:
        if key == "trial" and value and not self.settings["trial"]:
            self._releasing = True  # sluk paent, foer relaeerne slippes
        self.settings[key] = value
        self._planned_at = None
        await self._save()
        await self.async_refresh()

    async def async_set_bathing(self, on: bool) -> None:
        self._lid.reset()
        self._bath_heat = on
        now = dt_util.utcnow()
        if on and not self._bathed_recently(now):
            self.care.bath(dt_util.as_local(now))
        await self.async_set("bathing", now.isoformat() if on else None)

    def _bathed_recently(self, since: datetime) -> bool:
        """Er der allerede talt et bad inden for et bads laengde foer dette tidspunkt?"""
        last = self.care.last_bath
        return bool(last) and datetime.fromisoformat(last) >= since - timedelta(hours=self.settings["duration"])

    def _today(self) -> date:
        return dt_util.as_local(dt_util.utcnow()).date()

    def bathing_until(self) -> datetime | None:
        since = self.settings["bathing"]
        if not since:
            return None
        # Et planlagt bads laengde maa ikke slukke varmen, mens nogen stadig er i.
        hours = max(self.settings["duration"], c.BATHING_HOURS)
        return datetime.fromisoformat(since) + timedelta(hours=hours)

    async def async_set_day(self, day: int, key: str, value) -> None:
        days = deepcopy(self.settings["days"])
        days[str(day)][key] = value
        await self.async_set("days", days)

    async def async_done(self, key: str) -> None:
        self.care.complete(key, self._today())
        await self._save()
        await self.async_refresh()

    async def async_set_water_changed(self, day: date) -> None:
        self.care.done["water_change"] = self.care.done["water_partial"] = day.isoformat()
        await self._save()
        await self.async_refresh()

    async def async_set_bathers(self, count: int) -> None:
        self.care.set_bathers(count)
        await self._save()
        await self.async_refresh()

    async def async_enter(self, key: str, value: float) -> None:
        self.entered[key] = value
        if key in ADDITIONS:
            # Noget i vandet: bland med det samme. "Intet" fortryder et forkert tryk.
            if value:
                await self.async_mix()
                return
            if not any(self.entered.get(k) for k in ADDITIONS):
                await self.async_set("mix_until", None)
                return
        await self.async_refresh()

    async def async_mix(self) -> None:
        """Koer pumpen et stykke tid, saa det, der er haeldt i, bliver blandet."""
        minutes = self.settings["mix_minutes"]
        until = dt_util.utcnow() + timedelta(minutes=minutes) if minutes else None
        await self.async_set("mix_until", until.isoformat() if until else None)

    def mixing_until(self) -> datetime | None:
        value = self.settings["mix_until"]
        until = datetime.fromisoformat(value) if value else None
        return until if until and until > dt_util.utcnow() else None

    def enabled_measurements(self) -> set[str]:
        chosen = self.conf.get(c.CONF_MEASUREMENTS)
        return set(c.DEFAULT_MEASUREMENTS if chosen is None else chosen) & MEASUREMENTS.keys()

    def enabled_additions(self) -> set[str]:
        chosen = self.conf.get(c.CONF_ADDITIONS)
        return set(c.DEFAULT_ADDITIONS if chosen is None else chosen) & ADDITIONS.keys()

    async def async_save_measurement(self) -> None:
        # 0 af et middel betyder, at intet er haeldt i.
        enabled = self.enabled_measurements() | self.enabled_additions()
        values = {k: v for k, v in self.entered.items() if k in enabled and (v or k not in ADDITIONS)}
        if not values:
            self.entered = {}
            await self.async_refresh()
        if not self.care.measure(values, self._today()):
            return
        self.entered = {}
        await self._save()
        await self.async_refresh()

    async def _watch_lid(self) -> None:
        """Hurtigere afkoling end normalt tyder paa, at laaget er glemt."""
        ratio = self.model.last_ratio
        if ratio is None:
            return
        self.settings["lid_ratio"] = round(ratio, 2)
        notice = f"{c.DOMAIN}_lid"
        if ratio >= LID_WARN and not self.settings["lid_alarm"]:
            self.settings["lid_alarm"] = True
            text = (
                f"Badet taber varme {ratio:.1f} gange hurtigere end normalt. Er laaget glemt?"
                if self._danish() else
                f"The tub is losing heat {ratio:.1f} times faster than normal. Is the lid left off?"
            )
            persistent_notification.async_create(self.hass, text, "Advanced Hot Tub", notice)
            await self._notify(text)
        elif ratio < LID_CLEAR and self.settings["lid_alarm"]:
            self.settings["lid_alarm"] = False
            persistent_notification.async_dismiss(self.hass, notice)

    async def _watch_ready(self, now: datetime, temp: float | None, sessions: list, until) -> None:
        """Besked, naar badet er klar til det planlagte bad, og naar det ikke naas."""
        if not self.settings["ready_notice"] or temp is None or until:
            return
        for session in sessions:
            when = dt_util.as_local(session.start).strftime("%H:%M")
            key = session.start.isoformat()
            ready = temp >= session.target - TOLERANCE
            if ready and session.start - READY_WINDOW <= now <= session.start + timedelta(minutes=30):
                if self.settings["ready_sent"] != key:
                    self.settings["ready_sent"] = key
                    await self._save()
                    await self._notify(
                        f"Badet er klar: {temp:.1f} °C. Planlagt bad kl. {when}."
                        if self._danish() else
                        f"The tub is ready: {temp:.1f} °C. Bath planned at {when}.",
                        ready=True,
                    )
                return
            if not ready and session.start - LATE_AT <= now < session.start:
                if self.settings["late_sent"] != key:
                    self.settings["late_sent"] = key
                    await self._save()
                    expected = self._ready[0] if self._ready else None
                    if expected is None or expected > session.start + timedelta(minutes=10):
                        at = dt_util.as_local(expected).strftime("%H:%M") if expected else None
                        await self._notify(
                            (f"Badet naar ikke {session.target:.0f} °C til kl. {when}; "
                             + (f"tidligst klar kl. {at}." if at else "det er ikke til at sige hvornaar."))
                            if self._danish() else
                            (f"The tub will not reach {session.target:.0f} °C by {when}; "
                             + (f"earliest ready {at}." if at else "no ready time can be given.")),
                            ready=True,
                        )
                return

    async def _notify(self, message: str, ready: bool = False) -> None:
        """Send til de valgte telefoner. En fejl her maa aldrig stoppe styringen."""
        who = (self.conf.get(c.CONF_NOTIFY_READY) if ready else None) or self.conf.get(c.CONF_NOTIFY)
        for name in str(who or "").split(","):
            name = name.strip().removeprefix("notify.")
            if not name:
                continue
            try:
                await self.hass.services.async_call(
                    "notify", name, {"title": "Advanced Hot Tub", "message": message}, blocking=False
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Kunne ikke sende besked til %s: %s", name, err)

    async def _watch_relay(self, now: datetime) -> dict | None:
        """Temperaturen i det relae, der taender varmen. Siger til, men stopper ikke varmen."""
        entity = self.conf.get(c.CONF_RELAY_TEMP)
        temp = self._number(c.CONF_RELAY_TEMP) if entity else None
        if temp is None:
            return None
        today = dt_util.as_local(now).date()
        if not self._relay_max or self._relay_max[0] != today or temp > self._relay_max[1]:
            self._relay_max = (today, temp)
        warn = self.settings["relay_warn"]
        notice = f"{c.DOMAIN}_relay"
        if temp >= warn and not self._relay_alarm:
            self._relay_alarm = True
            text = (
                f"Relæet til varmeren er {temp:.0f} °C (grænse {warn:.0f}). Varmen kører videre. "
                "Få klemmerne og relæet tjekket; lugter der brændt, så sluk på sikringen."
                if self._danish() else
                f"The heater relay is {temp:.0f} °C (limit {warn:.0f}). Heating continues. "
                "Have the terminals and relay checked; if it smells burnt, switch off at the fuse."
            )
            persistent_notification.async_create(self.hass, text, "Advanced Hot Tub", notice)
            await self._notify(text)
        elif self._relay_alarm and temp < warn - RELAY_NEAR:
            self._relay_alarm = False
            persistent_notification.async_dismiss(self.hass, notice)
        state = "for_varm" if temp >= warn else "varm" if temp >= warn - RELAY_NEAR else "god"
        return {"state": state, "temp": temp, "max": self._relay_max[1], "warn": warn}

    async def _watch_hot(self, temp: float | None) -> None:
        """Siger til, naar vandet er varmere, end man boer bade i."""
        if temp is None:
            return
        notice = f"{c.DOMAIN}_varmt"
        if temp > HOT_WARN and not self._hot_alarm:
            self._hot_alarm = True
            value = f"{temp:.1f}"
            text = (
                f"Vandet er {value.replace('.', ',')} °C. Det er for varmt: bad ikke, før det er kølet ned."
                if self._danish() else
                f"The water is {value} °C. That is too hot: do not bathe until it has cooled."
            )
            persistent_notification.async_create(self.hass, text, "Advanced Hot Tub", notice)
            await self._notify(text)
        elif self._hot_alarm and temp < HOT_CLEAR:
            self._hot_alarm = False
            persistent_notification.async_dismiss(self.hass, notice)

    def allowed_overtemp(self) -> float | None:
        """Det hoejeste, ejeren har tilladt i opsaetningen, eller None naar det er slaaet fra."""
        value = float(self.conf.get(c.CONF_OVERTEMP) or c.PLAN_MAX)
        return min(value, c.OVERTEMP_MAX) if value > c.PLAN_MAX else None

    def overtemp(self) -> float | None:
        """Den valgte overtemperatur lige nu (skyderen), aldrig over det tilladte."""
        allowed = self.allowed_overtemp()
        value = min(allowed or c.PLAN_MAX, self.settings["overtemp"])
        return value if value > c.PLAN_MAX else None

    def _max_temp(self) -> float:
        """Sikkerhedsstoppet haeves kun, mens planen netop nu gemmer overtemperatur."""
        plan_ = self._plan
        if not self.overtemp() or not plan_ or not plan_.heat_now or plan_.ceilings[0] <= c.PLAN_MAX:
            return c.MAX_TEMP
        return max(c.MAX_TEMP, min(plan_.ceilings[0], c.OVERTEMP_MAX) + 0.5)

    def _danish(self) -> bool:
        language = getattr(getattr(self.hass, "config", None), "language", "da")
        return language.startswith("da")

    async def _maintain(self, now: datetime) -> dict:
        today = dt_util.as_local(now).date()
        due = self.care.due(self.settings, today)
        late = overdue(due, today)
        notice = f"{c.DOMAIN}_vedligehold"
        if self.care.notified and not late:
            persistent_notification.async_dismiss(self.hass, notice)
        self.care.notified = [key for key in self.care.notified if key in late]
        new = [key for key in late if key not in self.care.notified]
        if new and dt_util.as_local(now).hour >= 9:  # ikke om natten
            text = ", ".join(TASKS[key][0 if self._danish() else 1] for key in late)
            persistent_notification.async_create(
                self.hass, text, title="Advanced Hot Tub", notification_id=notice
            )
            await self._notify(text)
            self.care.notified = list(late)
            await self._save()
        return {
            "due": due,
            "overdue": late,
            "wear": self.care.wear(self.settings, today),
            "advice": self.care.advice(self.enabled_measurements()),
        }

    async def async_reset_fault(self) -> None:
        self.controller.reset()
        persistent_notification.async_dismiss(self.hass, f"{c.DOMAIN}_fejl")
        await self._save()
        await self.async_refresh()

    async def async_shutdown_heater(self, _event: Event | None = None) -> None:
        async with self._lock:
            self._stopped = True  # intet maa taende igen efter dette
            if not self.settings["trial"] or self._releasing:
                heater_on = self._is_on(self.conf[c.CONF_HEATER])
                await self._switch(self.conf[c.CONF_HEATER], False)
                self.controller.shutdown(dt_util.utcnow(), heater_on)
                await self._save()

    async def _switch(self, entity_id: str, on: bool) -> None:
        await self.hass.services.async_call(
            "homeassistant",
            "turn_on" if on else "turn_off",
            {"entity_id": entity_id},
            blocking=True,
        )

    async def _renew_heater(self) -> bool:
        """Taend varmen direkte paa Shelly'en med udloeb, saa den slukker, hvis HA gaar ned."""
        host = self.conf[c.CONF_SHELLY_HOST].strip().rstrip("/")
        if "://" not in host:
            host = f"http://{host}"
        params = {
            "id": str(int(self.conf.get(c.CONF_SHELLY_ID, 0))),
            "on": "true",
            "toggle_after": str(c.FAILSAFE_SECONDS),
        }
        try:
            async with asyncio.timeout(5):
                async with async_get_clientsession(self.hass).get(
                    f"{host}/rpc/Switch.Set", params=params
                ) as response:
                    response.raise_for_status()
        except Exception as err:  # noqa: BLE001 - enhver fejl betyder: varm ikke
            _LOGGER.warning("Shelly svarer ikke, der varmes ikke: %s", err)
            return False
        return True

    def _number(self, key: str) -> float | None:
        state = self.hass.states.get(self.conf.get(key) or "")
        try:
            return float(state.state)
        except (AttributeError, ValueError):
            return None

    def _is_on(self, entity_id: str | None) -> bool:
        state = self.hass.states.get(entity_id or "")
        return state is not None and state.state == "on"

    def vacation(self, now: datetime | None = None) -> bool:
        """Er feriemode aktiv: slaaet til, og i dag ligger mellem fra og hjemme igen."""
        if not self.settings["vacation"]:
            return False
        today = dt_util.as_local(now or dt_util.utcnow()).date()
        start, back = self.settings["vacation_from"], self.settings["vacation_back"]
        return (not start or today >= date.fromisoformat(start)) and (
            not back or today < date.fromisoformat(back)
        )

    def _away(self, day: date) -> bool:
        """Ligger den dag i ferien?"""
        if not self.settings["vacation"]:
            return False
        start, back = self.settings["vacation_from"], self.settings["vacation_back"]
        return (not start or day >= date.fromisoformat(start)) and (
            not back or day < date.fromisoformat(back)
        )

    def effective_mode(self) -> str:
        """I ferien holdes badet kun frostfrit; planen forvarmer stadig til bade efter ferien."""
        mode = self.settings["mode"]
        if self.vacation() and mode != c.MODE_FROST:
            return c.MODE_PLANNED
        return mode

    def sessions(self, now: datetime) -> list[Session]:
        """Kommende og igangvaerende bade, i UTC."""
        length = timedelta(hours=self.settings["duration"])
        today = dt_util.as_local(now).date()
        starts = []
        for offset in range(-1, 8):
            day = today + timedelta(days=offset)
            setting = self.settings["days"][str(day.weekday())]
            if setting["on"] and not self._away(day):
                local = datetime.combine(
                    day, time.fromisoformat(setting["time"]), dt_util.get_default_time_zone()
                )
                starts.append(dt_util.as_utc(local))
        if self.settings["extra"]:
            extra = dt_util.as_utc(datetime.fromisoformat(self.settings["extra"]))
            if not self._away(dt_util.as_local(extra).date()):
                starts.append(extra)
        return sorted(
            (Session(s, s + length, self.settings["target"]) for s in starts if s + length > now),
            key=lambda s: s.start,
        )

    def _cheap_power(self, now: datetime, temp: float | None, mode: str, bathing: bool, empty: bool) -> dict:
        """Varm ekstra op, naar stroemmen er meget billig, saa badet taerer paa det bagefter."""
        slots = self._plan.slots if self._plan else []
        limit = None if self._prices_missing else cheap_limit(slots)
        price = slots[0].price if slots and not self._prices_missing else None
        result = {"active": False, "limit": limit, "price": price}
        if not self.settings["cheap_boost"] or limit is None or temp is None or bathing or empty:
            return result
        if mode == c.MODE_PLANNED:
            # Uden et bad inden for to doegn siver varmen vaek igen.
            if not any(s.start - now <= timedelta(hours=48) for s in self.sessions(now)):
                return result
        elif mode != c.MODE_SMART:
            return result
        if slots[0].estimated or price > limit:
            return result
        goal = min(c.PLAN_MAX, self.settings["cheap_temp"])
        result["active"] = temp < goal - TOLERANCE or (self._cheap["active"] and temp < goal)
        return result

    async def _make_plan(
        self, now: datetime, temp: float
    ) -> tuple[Plan, tuple[datetime, float] | None]:
        state = self.hass.states.get(self.conf[c.CONF_PRICE])
        prices = PriceTable(state.attributes if state else {})
        self._prices_missing = not prices
        if state and self.forecast_log.record(state.attributes, self._today(), dt_util.as_local):
            await self._save()
        # Uden priser varmes der stadig til tiden.
        price_at = prices.at if prices else lambda when: (0.0, True)
        sessions = self.sessions(now)
        settings = dict(self.settings)
        mode = self.effective_mode()
        measured, forecast = self._outdoor, self._weather
        heating = self._want_heat
        missing = self._prices_missing
        rate, loss = self.model.heat_rate, self.model.loss
        power = self.conf[c.CONF_WATTS] / 1000
        over, allowed_over = self.overtemp(), self.allowed_overtemp()

        def work():
            slots = make_slots(now, HORIZON, price_at)
            outdoor = [outdoor_at(forecast, measured, now, s.start) for s in slots]
            night = [not NIGHT_TO <= dt_util.as_local(s.start).hour < NIGHT_FROM for s in slots]
            # Gemmevarme kun, naar den er sat hoejere end badetemperaturen.
            store = settings["night_temp"] if settings["night_temp"] > settings["target"] else None
            base, compare = store, None
            store = max(base or 0, over) if over else base
            # Hvad koster planen med og uden overtemperatur? Regnes, saa snart den er tilladt.
            trial = over or allowed_over
            ready = earliest_ready(slots, temp, outdoor, settings["target"], rate, loss, power)
            def heat_plan(limit):
                if mode == c.MODE_PLANNED:
                    return plan(
                        slots, temp, outdoor, sessions, settings["min_temp"],
                        c.PLAN_MAX, rate, loss, power, store=limit, night=night,
                    )
                # Hold badet mellem bunden og badetemperaturen, billigst muligt.
                top = min(c.PLAN_MAX, settings["target"])
                return plan(
                    slots, temp, outdoor, sessions, min(settings["smart_min"], top),
                    c.PLAN_MAX, rate, loss, power, ceiling=top, store=limit, night=night,
                )

            if mode in (c.MODE_PLANNED, c.MODE_SMART):
                result = heat_plan(store)
                if trial and not missing:
                    without = heat_plan(base).cost
                    wanted = max(base or 0, trial)
                    with_it = result.cost if wanted == store else heat_plan(wanted).cost
                    compare = {"temp": trial, "uden": round(without, 2), "med": round(with_it, 2), "forskel": round(without - with_it, 2), "brugt": bool(over)}
            else:
                hold = slots
                if mode == c.MODE_ECO:
                    # Uden priser kan maxprisen ikke overholdes: saa varmes der ikke.
                    allowed = [not missing and s.price <= settings["max_price"] for s in hold]
                else:
                    allowed = [True] * len(hold)
                target = c.FROST_TEMP if mode == c.MODE_FROST else settings["target"]
                result = thermostat(
                    hold, temp, outdoor, target, allowed, heating, rate, loss, power
                )
            return result, None if missing else ready, compare

        return await self.hass.async_add_executor_job(work)

    async def _async_update_data(self) -> dict:
        async with self._lock:
            return await self._tick()

    async def _tick(self) -> dict:
        now = dt_util.utcnow()
        temp = self._number(c.CONF_TEMP)
        outdoor = self._number(c.CONF_OUTDOOR)
        if outdoor is not None:
            self._outdoor = outdoor
        await self._update_weather(now)
        relay = await self._watch_relay(now)
        await self._watch_hot(temp)
        self._box = self._number(c.CONF_BOX_TEMP) if self.conf.get(c.CONF_BOX_TEMP) else None
        # Udsigten kan kun goere frostsikringen mere forsigtig, aldrig mindre.
        self._cold = coldest(self._weather, self._outdoor, now, FROST_AHEAD)
        heater_on = self._is_on(self.conf[c.CONF_HEATER])
        pump_on = self._is_on(self.conf[c.CONF_PUMP])

        heating = heater_on
        if self.conf.get(c.CONF_HEATER_POWER):
            heating = (self._number(c.CONF_HEATER_POWER) or 0) > 200
        empty = self.settings["empty"]
        until = self.bathing_until()
        if until and (now >= until or empty or (temp is not None and self._lid.closed(now, temp))):
            self.settings["bathing"] = until = None
            self._lid.reset()
            self._planned_at = None
            await self._save()
        if until:
            self.model.forget()
        elif not empty and self.model.observe(now, temp, self._outdoor, heating):
            await self._watch_lid()
            await self._save()

        mode = self.effective_mode()
        if temp is None or empty:
            self._plan, self._ready, self._compare = None, None, None
        elif (
            self._plan is None
            or self._planned_at is None
            or mode not in (c.MODE_PLANNED, c.MODE_SMART)  # termostatstyring skal reagere med det samme
            or self._prices_missing  # efter opstart kommer priserne lidt senere
            or now - self._planned_at >= REPLAN
            or self._plan.slots[0].end <= now
        ):
            self._plan, self._ready, self._compare = await self._make_plan(now, temp)
            self._planned_at = now

        frost = temp is not None and (
            temp < c.FROST_TEMP - TOLERANCE or (self._want_heat and temp < c.FROST_TEMP)
        )
        want_heat = not empty and (frost or bool(self._plan and self._plan.heat_now))
        if until and temp is not None:
            # Under badet holdes temperaturen, uanset plan og pris.
            target = self.settings["target"]
            if temp >= target:
                self._bath_heat = False  # derefter med hysterese
            want_heat = want_heat or temp < target - TOLERANCE or (
                (self._bath_heat or self._want_heat) and temp < target
            )
        self._cheap = self._cheap_power(now, temp, mode, bool(until), empty)
        want_heat = want_heat or self._cheap["active"]
        running = pump_on
        if running and self.conf.get(c.CONF_PUMP_POWER):
            running = (self._number(c.CONF_PUMP_POWER) or 0) >= self.conf[c.CONF_PUMP_MIN_WATTS]
        if running:
            # Gemmes sammen med pumpetiden, saa den ogsaa kendes efter en genstart.
            self.settings["pump_last"] = now.isoformat()
        await self._count_runtime(now, running)
        await self._count_usage(now, heater_on, pump_on)
        if empty:
            self._filter, self._filter_now = [], False
        else:
            self._plan_filter(now)
        pipe = self._number(c.CONF_SECOND_TEMP) if self.conf.get(c.CONF_SECOND_TEMP) else None
        self._watch_pipes(now, pump_on, pipe)
        self._frost_every = 0.0 if empty else self._frost_interval(temp)
        other = bool(until) or bool(self.mixing_until()) or self._circulate(now) or self._filter_now
        flush_only = not (other or want_heat or heater_on)
        frost_run = self._frost_run(now, temp, pipe, pump_on, flush_only)
        want_pump = not empty and (other or frost_run)
        self._want_heat = want_heat

        trial = self.settings["trial"]
        if (not trial or self._releasing) and not self._stopped:
            state = await self._control(now, temp, pump_on, heater_on, want_heat, want_pump)
        else:
            state = "ville_varme" if want_heat else "ville_vente"
        if state == "cirkulerer" and frost_run and not other:
            state = "frostsikrer"

        sessions = self.sessions(now) if mode in (c.MODE_PLANNED, c.MODE_SMART) else []
        await self._watch_ready(now, temp, sessions, until)
        for session in sessions:
            if session.start <= now and not empty and not self._bathed_recently(session.start):
                self.care.bath(dt_util.as_local(now))
                await self._save()
        return {
            "state": state,
            "plan": self._plan,
            "ready": self._ready,
            "temp": temp,
            "sessions": sessions,
            "want_heat": want_heat,
            "frost_every": self._frost_every,
            "relay": relay,
            "compare": self._compare,
            "forecast_check": self.forecast_log.report(),
            "vacation": self.vacation(now),
            "box_temp": self._box,
            "coldest": round(self._cold, 1),
            "weather": bool(self._weather),
            "pipe_temp": self._pipe_temp,
            "filter": self._filter,
            "runtime": self.runtime(now),
            "used": self.usage.periods(dt_util.as_local(now).date()),
            "per_year": self.usage.per_year(dt_util.as_local(now).date()),
            "since": self.usage.totals["since"],
            "history": self.usage.history(),
            "maintenance": await self._maintain(now),
            "forecast": [] if self._prices_missing else self._forecast(),
            "fault": self.controller.fault,
            "cheap": self._cheap,
            "prices_missing": self._prices_missing,
        }

    def _price_now(self, now: datetime) -> float | None:
        state = self.hass.states.get(self.conf[c.CONF_PRICE])
        table = PriceTable(state.attributes if state else {})
        return table.at(now)[0] if table else None

    async def _count_usage(self, now: datetime, heater_on: bool, pump_on: bool) -> None:
        """Forbruget siden sidste maaling til den gaeldende pris."""
        if self._power:
            since, kw = self._power
            seconds = min((now - since).total_seconds(), 120)  # huller taeller ikke
            if kw > 0 and seconds > 0:
                self.usage.add(
                    dt_util.as_local(now).date(), kw * seconds / 3600, self._price_now(since)
                )
                self._unsaved_usage += seconds
        heat = self._number(c.CONF_HEATER_POWER)
        if heat is None:
            heat = self.conf[c.CONF_WATTS] if heater_on else 0.0
        pump = self._number(c.CONF_PUMP_POWER) or 0.0
        if pump_on and pump >= self.conf[c.CONF_PUMP_MIN_WATTS]:
            self._pump_kw = pump / 1000
        self._power = (now, (heat + pump) / 1000)
        if self._unsaved_usage >= 300:
            self._unsaved_usage = 0.0
            await self._save()

    def _forecast(self) -> list[dict]:
        """Ventet forbrug og pris pr. dag efter planen, inklusive pumpen."""
        plan_ = self._plan
        if not plan_:
            return []
        rows = []
        for slot, heating, energy in zip(plan_.slots, plan_.heat, plan_.used):
            local = dt_util.as_local(slot.start)
            if heating or any(a <= slot.start < b for a, b in self._filter):
                pumping = slot.hours
            else:
                pumping = measuring_hours(
                    local,
                    slot.hours,
                    self.settings["circulation_hours"],
                    self.settings["circulation_minutes"],
                )
            kwh = energy + pumping * self._pump_kw
            rows.append((local.date(), slot.hours, kwh, kwh * slot.price, slot.estimated))
        return forecast_days(rows)

    async def _count_runtime(self, now: datetime, running: bool) -> None:
        """Laegger tiden siden sidst til dagens pumpetid."""
        previous, self._last_tick = self._last_tick, now
        if previous is None or not running:
            return
        seconds = min((now - previous).total_seconds(), 120)  # huller taeller ikke
        today = dt_util.as_local(now).date()
        key = today.isoformat()
        self._runtime[key] = self._runtime.get(key, 0.0) + seconds / 3600
        oldest = (today - timedelta(days=8)).isoformat()
        self._runtime = {k: v for k, v in self._runtime.items() if k >= oldest}
        self._unsaved += seconds
        if self._unsaved >= 300:
            self._unsaved = 0.0
            await self._save()

    def runtime(self, now: datetime) -> tuple[float, float]:
        """Pumpetimer i dag og i denne uge."""
        today = dt_util.as_local(now).date()
        monday = (today - timedelta(days=today.weekday())).isoformat()
        week = sum(v for k, v in self._runtime.items() if k >= monday)
        return self._runtime.get(today.isoformat(), 0.0), week

    def _plan_filter(self, now: datetime) -> None:
        """Ekstra pumpekoersel, saa dagens og ugens minimum naas."""
        self._filter, self._filter_now = [], False
        day_min, week_min = self.settings["filter_day"], self.settings["filter_week"]
        if day_min <= 0 and week_min <= 0:
            return
        state = self.hass.states.get(self.conf[c.CONF_PRICE])
        table = PriceTable(state.attributes if state else {})
        slots = make_slots(now, HORIZON, table.at if table else lambda when: (0.0, True))
        heating = [(b["start"], b["end"]) for b in self._plan.blocks()] if self._plan else []
        busy = []
        for slot in slots:
            if any(start <= slot.start < end for start, end in heating):
                busy.append(slot.hours)
            else:
                busy.append(
                    measuring_hours(
                        dt_util.as_local(slot.start),
                        slot.hours,
                        self.settings["circulation_hours"],
                        self.settings["circulation_minutes"],
                    )
                )
        chosen = plan_filter(
            [s.price for s in slots],
            [s.hours for s in slots],
            [dt_util.as_local(s.start).date() for s in slots],
            busy,
            {date.fromisoformat(k): v for k, v in self._runtime.items()},
            day_min,
            week_min,
        )
        for slot, run in zip(slots, chosen):
            if not run:
                continue
            if self._filter and self._filter[-1][1] == slot.start:
                self._filter[-1] = (self._filter[-1][0], slot.end)
            else:
                self._filter.append((slot.start, slot.end))
        self._filter_now = chosen[0]

    async def _update_weather(self, now: datetime) -> None:
        """Henter timeudsigten. Uden den regnes med temperaturen lige nu."""
        entity = self.conf.get(c.CONF_WEATHER)
        if not entity or (self._weather_at and now - self._weather_at < WEATHER_EVERY):
            return
        state = self.hass.states.get(entity)
        if state is None or state.state in ("unavailable", "unknown"):
            return  # vejrtjenesten er ikke klar endnu (fx lige efter genstart): proev igen
        self._weather_at = now
        try:
            result = await self.hass.services.async_call(
                "weather", "get_forecasts", {"entity_id": entity, "type": "hourly"},
                blocking=True, return_response=True,
            )
            self._weather = parse(result[entity]["forecast"])
        except Exception as err:  # noqa: BLE001 - udsigten maa aldrig stoppe styringen
            _LOGGER.warning("Kunne ikke hente vejrudsigten fra %s: %s", entity, err)
        # En gammel udsigt, der er udloebet, bruges ikke.
        if self._weather and self._weather[-1][0] < now:
            self._weather = []

    def _equipment_ready(self) -> bool:
        """Efter en genstart melder udstyret sig ikke paa en gang: vent i stedet for at fejle."""
        keys = (c.CONF_PUMP, c.CONF_HEATER, c.CONF_PUMP_POWER, c.CONF_FLOW)
        for key in keys:
            if not self.conf.get(key):
                continue
            state = self.hass.states.get(self.conf[key])
            if state is None or state.state in ("unavailable", "unknown"):
                return False
        return True

    def _circulate(self, now: datetime) -> bool:
        """Maalekoersel med jaevne mellemrum."""
        minutes = self.settings["circulation_minutes"]
        hours = self.settings["circulation_hours"]
        local = dt_util.as_local(now)
        if not hours or (local.hour * 60 + local.minute) % (hours * 60) >= minutes:
            return False
        return not self._covered(now, timedelta(hours=hours / 2), timedelta(minutes=minutes))

    def _covered(self, now: datetime, reach: timedelta, needed: timedelta) -> bool:
        """Har pumpen lige koert, eller skal den snart alligevel for at varme?"""
        if self._last_run and now - self._last_run < reach:
            return True
        blocks = self._plan.blocks() if self._plan else []
        return any(b["start"] - now < reach and b["end"] - max(b["start"], now) >= needed for b in blocks)

    def _watch_pipes(self, now: datetime, pump_on: bool, pipe: float | None) -> None:
        """Naar pumpen starter efter stilstand, viser foeleren, hvor kolde roerene blev."""
        since = self._pump_since
        if since and since[0] and now - since[1] >= timedelta(minutes=self.settings["circulation_minutes"]):
            self._last_run = now
        if self._pump_since is None:
            self._pump_since = (pump_on, now)
        elif self._pump_since[0] != pump_on:
            # Foerste maaling efter start er stadig det vand, der har staaet.
            if pump_on and pipe is not None and now - self._pump_since[1] >= STILL:
                self._pipe_temp = pipe
            self._pump_since = (pump_on, now)

    def _frost_interval(self, water: float | None) -> float:
        """Grundtrinnet efter kulden, rettet efter det, roerene har vist."""
        if self._box is not None and self._box >= BOX_WARM:
            return 0.0  # der, hvor roerene ligger, er der lunt
        hours = frost_every(self._cold, water)
        if not hours or self._pipe_temp is None:
            return hours
        if self._pipe_temp < PIPE_COLD:
            return max(hours / 2, 0.5)
        if self._pipe_temp >= PIPE_WARM and self._cold >= FROST_STEPS[0][0]:
            return min(hours * 2, 4.0)
        return hours

    def _frost_run(
        self, now: datetime, water: float | None, pipe: float | None, pump_on: bool, flush_only: bool
    ) -> bool:
        """Kort koersel, saa vandet i roerene ikke fryser."""
        if self._box is not None and self._box < BOX_COLD:
            return True
        if not self._frost_every:
            return False
        # Foeleren kan vaere direkte kold, selv om det ikke er tid endnu.
        if pipe is not None and water is not None and pipe < PIPE_DANGER and water - pipe > SAME_TEMP:
            return True
        local = dt_util.as_local(now)
        period = int(self._frost_every * 60)
        window, into = divmod(local.hour * 60 + local.minute, period)
        key = (local.date(), period, window)
        if not pump_on and self._last_run and now - self._last_run < timedelta(minutes=period / 4):
            return False
        if into >= max(self.settings["circulation_minutes"], 10) or (flush_only and self._frost_done == key):
            return False
        if (
            flush_only and pump_on and pipe is not None and water is not None
            and self._pump_since[0] and now - self._pump_since[1] >= FLUSH
            and abs(water - pipe) <= SAME_TEMP
        ):
            self._frost_done = key
            return False
        return True

    async def _control(
        self,
        now: datetime,
        temp: float | None,
        pump_on: bool,
        heater_on: bool,
        want_heat: bool,
        want_pump: bool,
    ) -> str:
        releasing = self.settings["trial"]
        pump_ok = True
        if self.conf.get(c.CONF_PUMP_POWER):
            pump_ok = (self._number(c.CONF_PUMP_POWER) or 0) >= self.conf[c.CONF_PUMP_MIN_WATTS]
        if self.conf.get(c.CONF_FLOW):
            pump_ok = pump_ok and self._is_on(self.conf[c.CONF_FLOW])
        fault_before = self.controller.fault
        ready = self._equipment_ready()
        second = None
        if self.conf.get(c.CONF_SECOND_TEMP):
            second = self._number(c.CONF_SECOND_TEMP)
            if second is None:
                temp = None  # uden begge foelere varmes der ikke
        memory_before = self.controller.memory()
        command = self.controller.update(
            Inputs(
                now=now,
                want_heat=want_heat and ready and not releasing,
                want_pump=want_pump and not releasing,
                temp=temp,
                second_temp=second,
                check_stall=not self.settings["bathing"],
                max_temp=self._max_temp(),
                pump_on=pump_on,
                heater_on=heater_on,
                pump_ok=pump_ok,
                overheat=any(self._is_on(e) for e in self.conf.get(c.CONF_OVERHEAT) or []),
                empty=self.settings["empty"] and not releasing,
            )
        )
        # Varmen slukkes foer pumpen og taendes efter den.
        if heater_on and not command.heater:
            await self._switch(self.conf[c.CONF_HEATER], False)
        if command.pump != pump_on:
            await self._switch(self.conf[c.CONF_PUMP], command.pump)
        state = command.state
        if want_heat and not ready and not releasing and not self.controller.fault:
            state = "venter_paa_udstyr"
        if command.heater:
            if not self.conf.get(c.CONF_SHELLY_HOST):
                if not heater_on:
                    await self._switch(self.conf[c.CONF_HEATER], True)
            elif not await self._renew_heater():
                state = "shelly_svarer_ikke"
                if heater_on:
                    await self._switch(self.conf[c.CONF_HEATER], False)

        if self.controller.fault and self.controller.fault != fault_before:
            persistent_notification.async_create(
                self.hass,
                f"Varmen er slukket: {self.controller.fault.replace('_', ' ')}. "
                "Tjek badet og tryk 'Nulstil fejl'.",
                title="Advanced Hot Tub",
                notification_id=f"{c.DOMAIN}_fejl",
            )
            await self._notify(f"Varmen er slukket: {self.controller.fault.replace('_', ' ')}.")
            await self._save()
        if self.controller.memory() != memory_before:
            await self._save()
        if releasing and not command.pump:
            self._releasing = False
        return state
