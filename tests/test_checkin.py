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


class TestParsing(unittest.TestCase):
    def test_parse_lift(self):
        self.assertEqual(checkin.parse_lift("Bench Press 60x8"), {"name": "bench press", "weight": 60.0, "reps": 8})
        self.assertEqual(checkin.parse_lift("squat 82.5 x 5 x 3")["weight"], 82.5)
        self.assertEqual(checkin.parse_lift("pull-up bwx8"), {"name": "pull-up", "weight": 0.0, "reps": 8})
        with self.assertRaises(ValueError):
            checkin.parse_lift("squat heavy")

    def test_round_trip(self):
        e = {"date": "2026-01-05", "weight_kg": 80.2, "waist_cm": 90, "energy": 4, "sleep_h": 6.5,
             "lifts": [checkin.parse_lift("squat 100x5"), checkin.parse_lift("push-up bwx20")], "notes": "good week"}
        text = checkin.LOG_HEADER + "\n" + checkin.format_entry(e)
        parsed = checkin.parse_log(text)
        self.assertEqual(len(parsed), 1)
        p = parsed[0]
        self.assertEqual(p["weight_kg"], 80.2)
        self.assertEqual(p["notes"], "good week")
        self.assertEqual([l["name"] for l in p["lifts"]], ["squat", "push-up"])

    def test_entries_sorted(self):
        text = "## 2026-02-01\n- weight_kg: 80\n\n## 2026-01-01\n- weight_kg: 81\n"
        self.assertEqual([e["date"] for e in checkin.parse_log(text)], ["2026-01-01", "2026-02-01"])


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
    def test_stall_detection(self):
        es = [entry(i, lifts=[checkin.parse_lift(s)]) for i, s in
              enumerate(["squat 80x5", "squat 82.5x5", "squat 82.5x4", "squat 82.5x5"])]
        lt = checkin.lift_trends(es)["squat"]
        self.assertEqual(lt["sessions_since_best"], 2)
        self.assertTrue(lt["stalled"])

    def test_progressing(self):
        es = [entry(i, lifts=[checkin.parse_lift(f"press 40x{r}")]) for i, r in enumerate([6, 7, 8])]
        self.assertFalse(checkin.lift_trends(es)["press"]["stalled"])

    def test_bodyweight_uses_reps(self):
        es = [entry(i, lifts=[checkin.parse_lift(f"pull-up bwx{r}")]) for i, r in enumerate([5, 6])]
        self.assertEqual(checkin.lift_trends(es)["pull-up"]["best"], 6)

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


class TestCLI(unittest.TestCase):
    def test_add_then_trends(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = str(Path(tmp) / "sub" / "log.md")
            for d, w in [("2026-03-01", 82.0), ("2026-03-08", 81.6), ("2026-03-15", 81.1)]:
                code, out, err = run_cli(checkin.main, ["--log", log, "add", "--date", d, "--weight-kg", str(w),
                                                        "--lift", "deadlift 120x5", "--sleep-h", "7"])
                self.assertEqual(code, 0, err)
            text = Path(log).read_text()
            self.assertTrue(text.startswith("# metabolift progress log"))
            self.assertEqual(text.count("## 2026-03"), 3)
            code, out, _ = run_cli(checkin.main, ["--log", log, "trends", "--goal", "cut", "--json"])
            self.assertEqual(code, 0)
            result = json.loads(out)
            self.assertEqual(result["weight"]["verdict"], "on_track")
            self.assertTrue(result["lifts"]["deadlift"]["stalled"])

    def test_imperial_add(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = str(Path(tmp) / "log.md")
            run_cli(checkin.main, ["--log", log, "add", "--date", "2026-03-01", "--weight-lb", "180",
                                   "--waist-in", "34", "--glucose-mgdl", "99"])
            e = checkin.parse_log(Path(log).read_text())[0]
            self.assertEqual(e["weight_kg"], 81.6)
            self.assertEqual(e["waist_cm"], 86.4)
            self.assertEqual(e["fasting_glucose_mmol"], 5.5)

    def test_markdown_skips_missing_metrics(self):
        t = checkin.trends([entry(0, weight_kg=80, sleep_h=6)], goal="cut")
        md = checkin.trends_markdown(t)
        self.assertIn("sleep 6.0 h", md)
        self.assertNotIn("None", md)
        self.assertIn("not enough data", md)

    def test_empty_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run_cli(checkin.main, ["--log", str(Path(tmp) / "none.md"), "trends"])
            self.assertEqual(code, 0)
            self.assertIn("No check-ins", out)

    def test_withheld_for_general_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            prof = Path(tmp) / "profile.md"
            prof.write_text("---\nsafety_flags: [disordered_eating]\n---\n")
            code, out, _ = run_cli(checkin.main, ["--log", str(Path(tmp) / "l.md"), "trends", "--profile", str(prof)])
            self.assertEqual(code, 3)

    def test_bad_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, _ = run_cli(checkin.main, ["--log", str(Path(tmp) / "l.md"), "add", "--date", "yesterday"])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
