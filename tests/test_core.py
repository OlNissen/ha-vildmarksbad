import json
import importlib.util
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

PACKAGE = Path(__file__).parents[1] / "custom_components" / "vildmarksbad"


def load(name):
    """Indlaeser en fil uden Home Assistant og uden at skygge for standardbiblioteket."""
    spec = importlib.util.spec_from_file_location(f"vm_{name}", PACKAGE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


controller, planner = load("controller"), load("planner")
AFTERRUN, Controller, Inputs = controller.AFTERRUN, controller.Controller, controller.Inputs
Session, make_slots, plan = planner.Session, planner.make_slots, planner.plan
earliest_ready, thermostat = planner.earliest_ready, planner.thermostat
PriceTable = load("prices").PriceTable
ThermalModel = load("thermal").ThermalModel
filterplan = load("filterplan")
usage = load("usage")
bathing = load("bathing")
maintenance = load("maintenance")

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def price_at(when):
    return (1.0 if when.hour < 6 else 3.0), False


def run(temp, sessions, min_temp=5.0, hours=48, loss=0.008, now=NOW):
    slots = make_slots(now, timedelta(hours=hours), price_at)
    return plan(slots, temp, 2.0, sessions, min_temp, 41.0, 1.46, loss, 1.7)


def bath(hours_ahead, target=40.0, duration=3):
    start = NOW + timedelta(hours=hours_ahead)
    return Session(start, start + timedelta(hours=duration), target)


class PlannerTest(unittest.TestCase):
    def test_no_bath_no_heat(self):
        self.assertFalse(any(run(20, []).heat))

    def test_warm_for_the_bath_and_during_it(self):
        session = bath(30)
        result = run(30, [session])
        self.assertEqual(result.shortfalls, [])
        for slot, temp in zip(result.slots, result.temps):
            if session.start <= slot.end <= session.end:
                self.assertGreaterEqual(temp, session.target - 0.3)
        self.assertLessEqual(max(result.temps), 41.0 + 1e-6)

    def test_uses_cheap_night_hours(self):
        result = run(35, [bath(30)])
        cheap = sum(h for s, h in zip(result.slots, result.heat) if s.price == 1.0)
        self.assertGreater(cheap, sum(result.heat) / 2)

    def test_nothing_after_last_bath(self):
        session = bath(20)
        result = run(35, [session])
        self.assertFalse(any(h for s, h in zip(result.slots, result.heat) if s.start >= session.end))

    def test_reports_shortfall_and_heats_flat_out(self):
        result = run(10, [bath(5)])
        self.assertEqual(len(result.shortfalls), 1)
        self.assertTrue(all(result.heat[:20]))

    def test_minimum_temperature_heats_now(self):
        self.assertTrue(run(3, [], min_temp=8).heat_now)

    def test_week_horizon_is_fast_even_in_the_worst_case(self):
        start = datetime.now()
        result = run(8, [bath(24 * d + 8) for d in range(7)], min_temp=35, hours=168)
        self.assertEqual(len(result.slots), 672)
        self.assertLess((datetime.now() - start).total_seconds(), 15)

    def test_long_horizon_is_fast(self):
        start = datetime.now()
        run(12, [bath(24 * d + 8) for d in range(5)], min_temp=30, hours=120)
        self.assertLess((datetime.now() - start).total_seconds(), 5)


class HoldTest(unittest.TestCase):
    def hold(self, temp, target=40.0, allowed=None, heating=False):
        slots = make_slots(NOW, timedelta(hours=24), price_at)
        allowed = allowed or [True] * len(slots)
        return thermostat(slots, temp, 2.0, target, allowed, heating, 1.46, 0.008, 1.7)

    def test_heats_now_and_stops_at_target(self):
        self.assertTrue(self.hold(35).heat_now)
        self.assertFalse(self.hold(40.0, heating=True).heat_now)
        self.assertLessEqual(max(self.hold(35).temps), 40.0 + 1e-6)

    def test_hysteresis(self):
        self.assertFalse(self.hold(39.8).heat_now)
        self.assertTrue(self.hold(39.8, heating=True).heat_now)

    def test_only_when_allowed(self):
        slots = make_slots(NOW, timedelta(hours=24), price_at)
        result = self.hold(20, allowed=[s.price <= 1.5 for s in slots])
        self.assertTrue(any(result.heat))
        self.assertTrue(all(s.price <= 1.5 for s, h in zip(result.slots, result.heat) if h))

    def test_earliest_ready(self):
        slots = make_slots(NOW, timedelta(hours=48), price_at)
        when, cost = earliest_ready(slots, 30.0, 2.0, 40.0, 1.46, 0.008, 1.7)
        hours = (when - NOW).total_seconds() / 3600
        self.assertTrue(7 < hours < 10, hours)
        self.assertGreater(cost, 0)
        self.assertEqual(earliest_ready(slots, 41.0, 2.0, 40.0, 1.46, 0.008, 1.7), (NOW, 0.0))
        self.assertIsNone(earliest_ready(slots, 10.0, 2.0, 40.0, 0.3, 0.02, 1.7))


class FilterTest(unittest.TestCase):
    def week(self, day_min, week_min, done=None, busy=0.0, start=datetime(2026, 12, 14)):
        slots = [start + timedelta(minutes=15 * i) for i in range(7 * 96)]
        prices = [1.0 if s.hour < 6 else 3.0 for s in slots]
        chosen = filterplan.plan_filter(
            prices, [0.25] * len(slots), [s.date() for s in slots], [busy] * len(slots),
            done or {}, day_min, week_min,
        )
        per_day = {}
        for slot, run in zip(slots, chosen):
            if run:
                self.assertEqual(slot.hour < 6 or day_min > 6, True)
                per_day[slot.date()] = per_day.get(slot.date(), 0) + 0.25
        return per_day

    def test_daily_minimum_in_cheap_hours(self):
        per_day = self.week(2.0, 0)
        self.assertEqual(set(per_day.values()), {2.0})
        self.assertEqual(len(per_day), 7)

    def test_run_time_already_done_counts(self):
        monday = datetime(2026, 12, 14).date()
        self.assertEqual(self.week(2.0, 0, done={monday: 1.5})[monday], 0.5)

    def test_week_minimum_tops_up(self):
        self.assertEqual(sum(self.week(1.0, 20.0).values()), 20.0)

    def test_nothing_extra_when_pump_runs_anyway(self):
        self.assertEqual(self.week(2.0, 10.0, busy=0.25), {})

    def test_measuring_runs_cover_part_of_a_quarter(self):
        hours = filterplan.measuring_hours(datetime(2026, 12, 14, 4, 0), 0.25, 2, 10)
        self.assertAlmostEqual(hours, 10 / 60)


class SmartTest(unittest.TestCase):
    def test_keeps_warm_and_heats_when_cheap(self):
        start = datetime(2026, 12, 14, tzinfo=timezone.utc)
        slots = planner.make_slots(
            start, timedelta(days=3), lambda t: (0.5 if t.hour < 6 else 2.0, False)
        )
        result = planner.plan(slots, 40.0, 0.0, [], 38.0, 41.0, 0.91, 0.0033, 1.7, ceiling=41.0)
        self.assertGreaterEqual(min(result.temps), 37.7 - 1e-6)
        self.assertLessEqual(max(result.temps), 41.0 + 1e-6)
        cheap = sum(u for s, u in zip(result.slots, result.used) if s.start.hour < 6)
        self.assertGreater(cheap / result.energy_kwh, 0.9)


class TranslationTest(unittest.TestCase):
    def test_all_languages_have_the_same_texts(self):
        folder = Path(__file__).parents[1] / "custom_components" / "vildmarksbad" / "translations"

        def keys(node, path=""):
            if not isinstance(node, dict):
                return {path}
            return set().union(*(keys(v, f"{path}.{k}") for k, v in node.items()))

        files = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in folder.glob("*.json")}
        self.assertEqual(set(files), {"da", "de", "en", "nb", "sv"})
        for lang, data in files.items():
            self.assertEqual(keys(data), keys(files["en"]), lang)


class CareTest(unittest.TestCase):
    SETTINGS = {
        "water_test_days": 7, "filter_clean_days": 60, "filter_clean_baths": 10,
        "partial_baths": 15, "water_change_baths": 60, "water_change_days": 180,
    }

    def setUp(self):
        self.today = datetime(2026, 12, 14).date()
        self.care = maintenance.Care(None, self.today)

    def test_water_wears_with_age_and_use(self):
        self.care.done["water_change"] = "2026-07-01"
        self.assertEqual(self.care.wear(self.SETTINGS, self.today), 92)
        self.care.person_baths = 60
        self.assertEqual(self.care.wear(self.SETTINGS, self.today), 100)
        due = self.care.due(self.SETTINGS, self.today)
        self.assertIn("water_change", maintenance.overdue(due, self.today))

    def test_partial_change_gives_more_time(self):
        self.care.done["water_change"] = "2026-07-01"
        self.care.person_baths = self.care.partial_baths = 20
        self.care.complete("water_partial", self.today)
        self.assertEqual((self.care.person_baths, self.care.partial_baths), (15, 0))
        self.assertEqual(self.care.wear(self.SETTINGS, self.today), 69)

    def test_stabilizer_forces_change_and_full_change_resets(self):
        self.care.measure({"cyanuric": 150}, self.today)
        self.assertEqual(self.care.wear(self.SETTINGS, self.today), 100)
        self.care.complete("water_change", datetime(2026, 12, 15).date())
        self.assertEqual(self.care.wear(self.SETTINGS, datetime(2026, 12, 15).date()), 0)

    def test_memory_round_trip(self):
        self.care.bath(datetime(2026, 12, 14, 19))
        again = maintenance.Care(self.care.memory(), self.today)
        self.assertEqual(again.memory(), self.care.memory())
        self.assertEqual(again.due(self.SETTINGS, self.today)["water_test"].isoformat(), "2026-12-15")


class CheapTest(unittest.TestCase):
    def slots(self, prices):
        start = datetime(2026, 12, 14, tzinfo=timezone.utc)
        return [planner.Slot(start + timedelta(hours=i), start + timedelta(hours=i + 1), p) for i, p in enumerate(prices)]

    def test_limit_is_cheapest_hours_and_clearly_below_mean(self):
        self.assertAlmostEqual(planner.cheap_limit(self.slots([0.2] * 15 + [2.0] * 85)), 0.2)
        # Flade priser: intet er ekstra billigt.
        self.assertLess(planner.cheap_limit(self.slots([1.0] * 48)), 1.0)
        # Negative priser: kun de billigste.
        self.assertAlmostEqual(planner.cheap_limit(self.slots([-2.0] * 15 + [-1.0] * 33)), -2.0)
        self.assertIsNone(planner.cheap_limit([]))


class LidTest(unittest.TestCase):
    def run_temps(self, temps):
        lid = bathing.LidGuess()
        start = datetime(2026, 12, 14, 19)
        for i, temp in enumerate(temps):
            if lid.closed(start + timedelta(minutes=10 * i), temp):
                return 10 * i
        return None

    def test_drop_then_rise_means_lid_on(self):
        self.assertEqual(self.run_temps([40.8, 40.0, 39.0, 38.0, 38.2, 38.6, 38.9]), 50)

    def test_steady_or_still_falling_does_not_stop(self):
        self.assertIsNone(self.run_temps([40.8] * 12))
        self.assertIsNone(self.run_temps([40.8 - 0.3 * i for i in range(12)]))


class UsageTest(unittest.TestCase):
    def test_periods(self):
        u = usage.Usage()
        day = datetime(2026, 12, 16).date()  # onsdag
        u.add(datetime(2026, 11, 30).date(), 5, 1.0)
        u.add(datetime(2026, 12, 6).date(), 3, 1.0)  # soendag i ugen foer
        u.add(datetime(2026, 12, 14).date(), 2, 2.0)
        u.add(day, 1, None)
        periods = u.periods(day)
        self.assertEqual(periods["today"], (1, 0))
        self.assertEqual(periods["week"], (3, 4))
        self.assertEqual(periods["month"], (6, 7))

    def test_forecast_skips_partial_last_day(self):
        d1, d2 = datetime(2026, 12, 14).date(), datetime(2026, 12, 15).date()
        rows = [(d1, 12, 1.0, 2.0, False), (d2, 5, 1.0, 1.0, True)]
        self.assertEqual(usage.forecast_days(rows), [{"dato": "2026-12-14", "kwh": 1.0, "kr": 2.0, "skoen": False}])


class PriceTest(unittest.TestCase):
    def test_both_formats_and_forecast(self):
        table = PriceTable(
            {
                "raw_today": [{"hour": "2026-12-13T13:00:00+01:00", "price": 2.0}],
                "raw_tomorrow": [
                    {"start": "2026-12-14T13:00:00+01:00", "end": "2026-12-14T13:15:00+01:00", "value": 4.0}
                ],
                "forecast": [{"hour": "2026-12-15T13:00:00+01:00", "price": 1.0}],
            }
        )
        self.assertEqual(table.at(NOW + timedelta(minutes=30)), (2.0, False))
        self.assertEqual(table.at(NOW + timedelta(days=2)), (1.05, True))
        self.assertEqual(table.at(NOW + timedelta(days=3)), (3.0, True))

    def test_empty(self):
        self.assertFalse(PriceTable({}))


def inputs(seconds=0, **kw):
    base = dict(
        now=NOW + timedelta(seconds=seconds), want_heat=True, want_pump=False, temp=35.0,
        max_temp=42.0, pump_on=False, heater_on=False, pump_ok=False, overheat=False,
    )
    base.update(kw)
    return Inputs(**base)


class ControllerTest(unittest.TestCase):
    def test_pump_before_heater_and_afterrun(self):
        c = Controller()
        first = c.update(inputs())
        self.assertEqual((first.pump, first.heater), (True, False))
        second = c.update(inputs(10, pump_on=True, pump_ok=True))
        self.assertTrue(second.heater)
        stop = c.update(inputs(60, want_heat=False, pump_on=True, heater_on=True, pump_ok=True))
        self.assertEqual((stop.pump, stop.heater), (True, False))
        later = c.update(inputs(61 + AFTERRUN.total_seconds(), want_heat=False, pump_on=True))
        self.assertFalse(later.pump)

    def test_no_flow_latches_fault(self):
        c = Controller()
        c.update(inputs(pump_on=True))
        out = c.update(inputs(31, pump_on=True))
        self.assertEqual((out.pump, out.heater, out.state), (False, False, "fejl"))
        self.assertFalse(c.update(inputs(600, pump_on=True, pump_ok=True)).heater)
        c.reset()
        self.assertTrue(c.update(inputs(900, pump_on=True, pump_ok=True)).heater)

    def test_flow_lost_while_heating_stops_heater(self):
        c = Controller()
        c.update(inputs(pump_on=True, pump_ok=True))
        out = c.update(inputs(10, pump_on=True, heater_on=True, pump_ok=False))
        self.assertFalse(out.heater)

    def test_no_flow_during_minimum_off_time_still_faults(self):
        c = Controller()
        c.update(inputs(pump_on=True, pump_ok=True))
        c.update(inputs(10, want_heat=False, pump_on=True, heater_on=True, pump_ok=True))
        c.update(inputs(20, pump_on=True))
        self.assertEqual(c.update(inputs(60, pump_on=True)).state, "fejl")

    def test_drained_tub_stops_everything_at_once(self):
        c = Controller()
        c.update(inputs(pump_on=True, pump_ok=True))
        out = c.update(inputs(10, pump_on=True, heater_on=True, pump_ok=True, empty=True))
        self.assertEqual((out.pump, out.heater, out.state), (False, False, "toemt"))

    def test_afterrun_survives_a_restart(self):
        old = Controller()
        old.update(inputs(pump_on=True, pump_ok=True))
        for memory in (old.memory(), {"heating": True, "afterrun": None}):
            new = Controller()
            new.restore(memory, inputs().now)
            out = new.update(inputs(60, want_heat=False, pump_on=True))
            self.assertEqual((out.pump, out.heater, out.state), (True, False, "efterloeb"))
            self.assertFalse(new.update(inputs(400, want_heat=False, pump_on=True)).pump)

    def test_hot_heater_water_means_too_little_flow(self):
        out = Controller().update(inputs(pump_on=True, pump_ok=True, second_temp=40.5))
        self.assertFalse(out.heater)
        self.assertTrue(Controller().update(inputs(pump_on=True, pump_ok=True, second_temp=35.8)).heater)

    def test_second_sensor_limits(self):
        out = Controller().update(inputs(pump_on=True, pump_ok=True, second_temp=42.5))
        self.assertFalse(out.heater)

    def test_heating_without_temperature_rise_faults(self):
        c = Controller()
        ok = dict(pump_on=True, pump_ok=True, heater_on=True)
        self.assertTrue(c.update(inputs(**ok)).heater)
        self.assertTrue(c.update(inputs(7000, **ok)).heater)
        out = c.update(inputs(7300, **ok))
        self.assertEqual((out.heater, out.pump, out.state), (False, True, "fejl"))

    def test_rising_temperature_never_stalls(self):
        c = Controller()
        for step in range(12):
            out = c.update(
                inputs(step * 3600, temp=20 + step * 0.8, pump_on=True, pump_ok=True, heater_on=True)
            )
            self.assertTrue(out.heater)

    def test_overheat_missing_sensor_and_max(self):
        ok = dict(pump_on=True, pump_ok=True)
        self.assertFalse(Controller().update(inputs(overheat=True, **ok)).heater)
        self.assertFalse(Controller().update(inputs(temp=None, **ok)).heater)
        self.assertFalse(Controller().update(inputs(temp=42.0, **ok)).heater)


class ThermalTest(unittest.TestCase):
    def test_usage_totals_per_year_and_since_start(self):
        from datetime import date
        u = usage.Usage({"2026-12-10": [2.0, 4.0]})  # allerede maalt foer totalerne fandtes
        self.assertEqual(u.total(), (2.0, 4.0))
        self.assertEqual(u.totals["since"], "2026-12-10")
        u.add(date(2026, 12, 31), 10.0, 2.0)
        u.add(date(2027, 1, 1), 5.0, 1.0)
        self.assertEqual(u.year(2026), (12.0, 24.0))
        self.assertEqual(u.year(2027), (5.0, 5.0))
        self.assertEqual(u.total(), (17.0, 29.0))
        self.assertEqual(u.periods(date(2027, 1, 2))["year"], (5.0, 5.0))
        u.add(date(2027, 3, 31), 1.0, 1.0)  # dagene smutter efter 70 dage, aarene ikke
        self.assertNotIn("2026-12-10", u.days)
        self.assertEqual(u.year(2026), (12.0, 24.0))
        self.assertIsNone(u.per_year(date(2026, 12, 20)))  # for faa dage til et skoen
        estimate = u.per_year(date(2027, 3, 31))
        self.assertEqual(estimate["dage"], 112)
        self.assertEqual(estimate["kwh"], round(18 / 112 * 365))

    def test_forgotten_lid_is_flagged_and_not_learned(self):
        model = ThermalModel(1.46, 0.008)
        t = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
        model.observe(t, 40.0, 0.0, False)
        t += timedelta(hours=6)
        model.observe(t, 38.0, 0.0, False)  # normal afkoling
        self.assertLess(model.last_ratio, 1.3)
        normal = model.loss
        temp = 38.0
        for window in (1, 2):  # noget hurtigere: to vinduer laeres der ikke af
            t += timedelta(hours=6)
            temp -= 3.5
            model.observe(t, temp, 0.0, False)
            self.assertGreater(model.last_ratio, 1.6)
            self.assertEqual(model.loss, normal, window)
        t += timedelta(hours=6)
        temp -= 3.5
        model.observe(t, temp, 0.0, False)  # det tredje: det er nu det nye normale
        self.assertGreater(model.loss, normal)

    def test_lid_off_for_days_is_never_learned(self):
        model = ThermalModel(0.96, 0.0033)
        t, temp = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc), 40.0
        model.observe(t, temp, 4.0, False)
        for _ in range(12):  # tre doegn
            t += timedelta(hours=6)
            temp = 4.0 + (temp - 4.0) * 0.8
            model.observe(t, temp, 4.0, False)
        self.assertEqual(model.loss, 0.0033)

    def test_learns_loss_and_rate(self):
        model = ThermalModel(1.46, 0.008)
        model.observe(NOW, 40.0, 0.0, False)
        self.assertTrue(model.observe(NOW + timedelta(hours=10), 36.0, 0.0, False))
        self.assertGreater(model.loss, 0.008)
        model.observe(NOW + timedelta(hours=11), 36.0, 0.0, True)
        self.assertTrue(model.observe(NOW + timedelta(hours=13), 37.0, 0.0, True))
        self.assertLess(model.heat_rate, 1.46)

    def test_ignores_missing_temperature(self):
        model = ThermalModel(1.46, 0.008)
        model.observe(NOW, None, 0.0, False)
        self.assertFalse(model.observe(NOW + timedelta(hours=10), 20.0, 0.0, False))


if __name__ == "__main__":
    unittest.main()
