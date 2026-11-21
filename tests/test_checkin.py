import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from helpers import run_cli

import checkin


def entry(day_offset, **kw):
    d = (dt.date(2026, 1, 1) + dt.timedelta(days=day_offset)).isoformat()
    return {"date": d, **kw}


# A get_progress result, as the MCP server returns it.
PROGRESS = {
    "weights": {"from": "2026-01-01", "to": "2026-01-22", "entries": [
        {"date": "2026-01-01", "weightKg": 80.0}, {"date": "2026-01-08", "weightKg": 80.1},
        {"date": "2026-01-15", "weightKg": 79.9}, {"date": "2026-01-22", "weightKg": 80.0}],
        "avg7": 80.0, "changePerWeekKg": 0},
    "checkins": {"checkins": [
        {"date": "2026-01-08", "waistCm": 88, "sleepHours": 6, "energy": 3, "stress": 4},
        {"date": "2026-01-22", "waistCm": 87, "sleepHours": 6.5, "stress": 5, "fastingGlucoseMmol": 5.8}]},
    "bests": {"bests": [
        {"exerciseId": "goblet-squat", "name": "Goblet squat", "e1rm": 32, "weightKg": 24, "reps": 10, "date": "2025-12-20"},
        {"exerciseId": "dumbbell-bench-press", "name": "Dumbbell bench press", "e1rm": 26, "weightKg": 20, "reps": 8, "date": "2026-01-20"}]},
}
TODAY = dt.date(2026, 1, 22)


class TestFromProgress(unittest.TestCase):
    def test_weights_and_checkins_merge_by_date(self):
        es = checkin.entries_from_progress(PROGRESS)
        self.assertEqual([e["date"] for e in es], ["2026-01-01", "2026-01-08", "2026-01-15", "2026-01-22"])
        self.assertEqual(es[1], {"date": "2026-01-08", "weight_kg": 80.1, "waist_cm": 88, "sleep_h": 6, "energy": 3, "stress": 4})
        self.assertEqual(es[3]["fasting_glucose_mmol"], 5.8)

    def test_bare_lists_and_missing_parts(self):
        es = checkin.entries_from_progress({"weights": [{"date": "2026-01-01", "weightKg": 70}]})
        self.assertEqual(es, [{"date": "2026-01-01", "weight_kg": 70.0}])
        self.assertEqual(checkin.entries_from_progress({}), [])

    def test_bad_dates_are_rejected(self):
        with self.assertRaises(ValueError):
            checkin.entries_from_progress({"checkins": {"checkins": [{"date": "yesterday", "energy": 3}]}})


class TestWeightTrend(unittest.TestCase):
    def test_single_point_never_changes_calories(self):
        t = checkin.weight_trend([entry(0, weight_kg=80)], "cut")
        self.assertEqual(t["status"], "insufficient_data")
        self.assertNotIn("kcal_change", t)

    def test_short_span_insufficient(self):
        es = [entry(i, weight_kg=80 - i * 0.2) for i in range(5)]
        self.assertEqual(checkin.weight_trend(es, "cut")["status"], "insufficient_data")

    def test_slope(self):
        pts = [(0, 80.0), (7, 79.5), (14, 79.0)]
        self.assertAlmostEqual(checkin.slope_per_week(pts), -0.5)

    def test_cut_on_track(self):
        es = [entry(d, weight_kg=w) for d, w in [(0, 80.0), (7, 79.6), (14, 79.2), (21, 78.8)]]
        t = checkin.weight_trend(es, "cut")
        self.assertEqual(t["verdict"], "on_track")
        self.assertEqual(t["kcal_change"], 0)

    def test_cut_stalled_suggests_less(self):
        es = [entry(d, weight_kg=w) for d, w in [(0, 80.0), (7, 80.1), (14, 79.9), (21, 80.0)]]
        t = checkin.weight_trend(es, "cut")
        self.assertEqual(t["verdict"], "above_band")
        self.assertEqual(t["kcal_change"], -checkin.KCAL_STEP)

    def test_bulk_too_slow_suggests_more(self):
        es = [entry(d, weight_kg=70.0) for d in (0, 7, 14)]
        t = checkin.weight_trend(es, "lean_bulk")
        self.assertEqual(t["kcal_change"], checkin.KCAL_STEP)

    def test_noisy_day_does_not_flip_trend(self):
        weights = [80.0, 79.7, 81.2, 79.1, 78.9]  # one high reading (water/salt)
        es = [entry(d * 5, weight_kg=w) for d, w in enumerate(weights)]
        self.assertEqual(checkin.weight_trend(es, "cut")["verdict"], "on_track")


class TestLiftsLabsWellbeing(unittest.TestCase):
    def test_stalled_when_best_is_three_weeks_old(self):
        lifts = checkin.lift_status(PROGRESS["bests"]["bests"], TODAY)
        self.assertTrue(lifts["goblet squat"]["stalled"])
        self.assertEqual(lifts["goblet squat"]["days_since_best"], 33)
        self.assertFalse(lifts["dumbbell bench press"]["stalled"])
        self.assertEqual(lifts["dumbbell bench press"]["best_set"], "20 x 8")

    def test_labs_reference_ranges(self):
        labs = checkin.lab_status([entry(0, fasting_glucose_mmol=6.1, hba1c_pct=5.4)])
        self.assertEqual(labs["fasting_glucose_mmol"]["status"], "above_reference")
        self.assertIn("discuss with your doctor", labs["fasting_glucose_mmol"]["action"])
        self.assertEqual(labs["hba1c_pct"]["status"], "within_reference")
        self.assertNotIn("action", labs["hba1c_pct"])
        self.assertEqual(checkin.lab_status([entry(0, fasting_glucose_mmol=3.5)])
                         ["fasting_glucose_mmol"]["status"], "below_reference")

    def test_wellbeing(self):
        wb = checkin.wellbeing([entry(0, sleep_h=6, stress=4), entry(1, sleep_h=6.5, stress=5)])
        self.assertTrue(wb["sleep_short"])
        self.assertTrue(wb["stress_high"])


class TestTrends(unittest.TestCase):
    def test_full_trends(self):
        t = checkin.trends(checkin.entries_from_progress(PROGRESS), goal="cut",
                           bests=PROGRESS["bests"]["bests"], today=TODAY)
        self.assertEqual(t["weight"]["verdict"], "above_band")
        self.assertEqual(t["waist_cm_change"], -1.0)
        self.assertEqual(t["labs"]["fasting_glucose_mmol"]["status"], "above_reference")
        self.assertTrue(t["wellbeing"]["stress_high"])

    def test_number_free_profiles_get_no_weight_waist_or_labs(self):
        t = checkin.trends(checkin.entries_from_progress(PROGRESS), goal="cut",
                           bests=PROGRESS["bests"]["bests"], today=TODAY, numbers_withheld=True)
        for key in ("weight", "waist_cm_change", "labs"):
            self.assertNotIn(key, t)
        self.assertIn("goblet squat", t["lifts"])
        md = checkin.trends_markdown(t)
        self.assertNotIn("kg", md.replace("kg/", ""))
        self.assertNotIn("Waist", md)

    def test_markdown_skips_missing_metrics(self):
        t = checkin.trends([entry(0, weight_kg=80, sleep_h=6)], goal="cut")
        md = checkin.trends_markdown(t)
        self.assertIn("sleep 6.0 h", md)
        self.assertNotIn("None", md)
        self.assertIn("not enough data", md)


class TestCLI(unittest.TestCase):
    def _write(self, tmp, name, data):
        path = Path(tmp) / name
        path.write_text(json.dumps(data))
        return str(path)

    def test_trends_from_app_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            progress = self._write(tmp, "progress.json", PROGRESS)
            profile = self._write(tmp, "profile.json", {"profile": {"goal": "lose", "age": 40}, "numbersWithheld": False})
            code, out, _ = run_cli(checkin.main, ["trends", "--progress", progress, "--app-profile", profile,
                                                  "--today", "2026-01-22", "--json"])
            self.assertEqual(code, 0)
            t = json.loads(out)
            self.assertEqual(t["goal"], "cut")  # app goal "lose" maps to the cut band
            self.assertEqual(t["weight"]["kcal_change"], -checkin.KCAL_STEP)

    def test_number_free_profile_from_the_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            progress = self._write(tmp, "progress.json", PROGRESS)
            profile = self._write(tmp, "profile.json", {"profile": {"age": 30}, "numbersWithheld": True})
            code, out, _ = run_cli(checkin.main, ["trends", "--progress", progress, "--app-profile", profile, "--json"])
            self.assertEqual(code, 0)
            self.assertNotIn("weight", json.loads(out))

    def test_nothing_logged_yet(self):
        with tempfile.TemporaryDirectory() as tmp:
            progress = self._write(tmp, "progress.json", {"weights": {"entries": []}, "checkins": {"checkins": []}, "bests": {"bests": []}})
            code, out, _ = run_cli(checkin.main, ["trends", "--progress", progress])
            self.assertEqual(code, 0)
            self.assertIn("No weigh-ins or check-ins", out)

    def test_missing_file(self):
        code, _, _ = run_cli(checkin.main, ["trends", "--progress", "/nonexistent.json"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
