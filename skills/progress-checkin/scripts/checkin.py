#!/usr/bin/env python3
# Generated from scripts/checkin.py by tools/build_skills.py. Edit the source, not this copy.
"""Progress trends from the metabolift app's data.

Commands:
  python3 checkin.py trends --progress /tmp/metabolift/progress.json \
      [--app-profile /tmp/metabolift/profile.json] [--weeks 3] [--goal cut] [--json]

--progress is a get_progress result saved as JSON:
  {"weights": {"entries": [{"date", "weightKg"}]},
   "checkins": {"checkins": [{"date", "waistCm", "sleepHours", "energy", "stress",
                              "fastingGlucoseMmol", "hba1cPct", "notes"}]},
   "bests": {"bests": [{"exerciseId", "name", "e1rm", "weightKg", "reps", "date"}]}}
(Logging happens through the MCP tools log_weight and log_checkin.)

Rules (deterministic, explained in skills/progress-checkin/references/adjustment-rules.md):
  - Weight trend needs >= 3 weigh-ins spanning >= 10 days; otherwise no calorie change.
  - Trend is a least-squares slope, as % of body weight per week, compared to the goal band.
  - A lift is stalled when its all-time best is 3+ weeks old (STALL_DAYS).
  - Number-free profiles (numbersWithheld) get no weight, waist or lab output: lifts and wellbeing only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_io  # noqa: E402

# Expected weekly change as % of body weight, (low, high).
GOAL_BANDS = {
    "cut": (-1.0, -0.25),
    "recomp": (-0.25, 0.25),
    "maintain": (-0.25, 0.25),
    "healthy": (-0.25, 0.25),
    "lean_bulk": (0.1, 0.5),
}
KCAL_STEP = 150
MIN_WEIGHINS = 3
MIN_SPAN_DAYS = 10
STALL_DAYS = 21
SLEEP_TARGET_H = 7
# Standard adult reference ranges (ADA). Used only to say in/out of range.
GLUCOSE_FASTING_MMOL = (3.9, 5.5)
HBA1C_PCT_MAX = 5.6

# App check-in field -> internal name.
CHECKIN_FIELDS = {
    "waistCm": "waist_cm",
    "sleepHours": "sleep_h",
    "energy": "energy",
    "stress": "stress",
    "fastingGlucoseMmol": "fasting_glucose_mmol",
    "hba1cPct": "hba1c_pct",
    "notes": "notes",
}


def _date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def _list(obj: Any, key: str) -> List[Dict[str, Any]]:
    """A list from a tool result, whether it's wrapped ({key: [...]}) or bare."""
    if isinstance(obj, dict):
        obj = obj.get(key, [])
    return [x for x in (obj or []) if isinstance(x, dict)]


def entries_from_progress(progress: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Merges weigh-ins and check-ins into one dated list, oldest first."""
    by_date: Dict[str, Dict[str, Any]] = {}
    for w in _list(progress.get("weights"), "entries"):
        if isinstance(w.get("date"), str) and isinstance(w.get("weightKg"), (int, float)):
            by_date.setdefault(w["date"], {"date": w["date"]})["weight_kg"] = float(w["weightKg"])
    for c in _list(progress.get("checkins"), "checkins"):
        if not isinstance(c.get("date"), str):
            continue
        entry = by_date.setdefault(c["date"], {"date": c["date"]})
        for app_key, key in CHECKIN_FIELDS.items():
            if c.get(app_key) is not None:
                entry[key] = c[app_key]
    for d in by_date:
        _date(d)  # rejects malformed dates
    return [by_date[d] for d in sorted(by_date)]


def slope_per_week(points: List[tuple]) -> float:
    """Least-squares slope of (day_offset, value) points, per 7 days."""
    n = len(points)
    mx = sum(p[0] for p in points) / n
    my = sum(p[1] for p in points) / n
    den = sum((p[0] - mx) ** 2 for p in points)
    if den == 0:
        return 0.0
    return 7 * sum((p[0] - mx) * (p[1] - my) for p in points) / den


def weight_trend(entries: List[Dict[str, Any]], goal: Optional[str]) -> Dict[str, Any]:
    pts = [(e["date"], float(e["weight_kg"])) for e in entries if e.get("weight_kg") is not None]
    if len(pts) < MIN_WEIGHINS:
        return {"status": "insufficient_data",
                "reason": f"{len(pts)} weigh-in(s) in the window; need {MIN_WEIGHINS}+ before changing calories"}
    d0 = _date(pts[0][0])
    span = (_date(pts[-1][0]) - d0).days
    if span < MIN_SPAN_DAYS:
        return {"status": "insufficient_data",
                "reason": f"weigh-ins span {span} days; need {MIN_SPAN_DAYS}+ before changing calories"}
    xy = [((_date(d) - d0).days, w) for d, w in pts]
    kg_wk = slope_per_week(xy)
    mean_w = sum(w for _, w in pts) / len(pts)
    pct_wk = 100 * kg_wk / mean_w
    out: Dict[str, Any] = {"status": "ok", "weighins": len(pts), "span_days": span,
                           "kg_per_week": round(kg_wk, 2), "pct_per_week": round(pct_wk, 2),
                           "start_kg": pts[0][1], "latest_kg": pts[-1][1]}
    if goal in GOAL_BANDS:
        lo, hi = GOAL_BANDS[goal]
        out["goal_band_pct"] = [lo, hi]
        if pct_wk < lo:
            out["verdict"], out["kcal_change"] = "below_band", +KCAL_STEP
        elif pct_wk > hi:
            out["verdict"], out["kcal_change"] = "above_band", -KCAL_STEP
        else:
            out["verdict"], out["kcal_change"] = "on_track", 0
    return out


def lift_status(bests: List[Dict[str, Any]], today: dt.date) -> Dict[str, Dict[str, Any]]:
    """Each lift's all-time best and how long ago it was set; stalled after STALL_DAYS."""
    out: Dict[str, Dict[str, Any]] = {}
    for b in bests:
        if not isinstance(b.get("date"), str):
            continue
        name = str(b.get("name") or b.get("exerciseId") or "lift").lower()
        days = (today - _date(b["date"])).days
        out[name] = {"best_e1rm": b.get("e1rm"), "best_set": f"{b.get('weightKg')} x {b.get('reps')}",
                     "best_date": b["date"], "days_since_best": days, "stalled": days >= STALL_DAYS}
    return out


def lab_status(entries: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    latest_g = next((e for e in reversed(entries) if e.get("fasting_glucose_mmol") is not None), None)
    if latest_g:
        v = float(latest_g["fasting_glucose_mmol"])
        lo, hi = GLUCOSE_FASTING_MMOL
        status = "below_reference" if v < lo else "above_reference" if v > hi else "within_reference"
        out["fasting_glucose_mmol"] = {"value": v, "date": latest_g["date"], "status": status,
                                       "reference": f"{lo}-{hi} mmol/L"}
    latest_a = next((e for e in reversed(entries) if e.get("hba1c_pct") is not None), None)
    if latest_a:
        v = float(latest_a["hba1c_pct"])
        out["hba1c_pct"] = {"value": v, "date": latest_a["date"],
                            "status": "above_reference" if v > HBA1C_PCT_MAX else "within_reference",
                            "reference": f"< {HBA1C_PCT_MAX + 0.1:.1f}%"}
    for v in out.values():
        if v["status"] != "within_reference":
            v["action"] = "Outside the standard reference range: discuss with your doctor."
    return out


def wellbeing(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    def avg(key):
        vals = [float(e[key]) for e in entries if e.get(key) is not None]
        return round(sum(vals) / len(vals), 1) if vals else None
    out = {"sleep_h": avg("sleep_h"), "energy": avg("energy"), "stress": avg("stress")}
    out["sleep_short"] = out["sleep_h"] is not None and out["sleep_h"] < SLEEP_TARGET_H
    out["stress_high"] = out["stress"] is not None and out["stress"] >= 4
    return out


def trends(entries: List[Dict[str, Any]], weeks: int = 3, goal: Optional[str] = None,
           bests: Optional[List[Dict[str, Any]]] = None, today: Optional[dt.date] = None,
           numbers_withheld: bool = False) -> Dict[str, Any]:
    today = today or dt.date.today()
    lifts = lift_status(bests or [], today)
    if not entries:
        return {"entries": 0, "window_days": weeks * 7, "numbers_withheld": numbers_withheld, "lifts": lifts}
    end = _date(entries[-1]["date"])
    start = end - dt.timedelta(days=weeks * 7)
    window = [e for e in entries if _date(e["date"]) >= start]
    out: Dict[str, Any] = {
        "entries": len(entries),
        "window_entries": len(window),
        "window_days": weeks * 7,
        "goal": goal,
        "numbers_withheld": numbers_withheld,
        "lifts": lifts,
        "wellbeing": wellbeing(window),
    }
    if not numbers_withheld:
        waists = [(e["date"], float(e["waist_cm"])) for e in window if e.get("waist_cm") is not None]
        out["weight"] = weight_trend(window, goal)
        out["waist_cm_change"] = round(waists[-1][1] - waists[0][1], 1) if len(waists) >= 2 else None
        out["labs"] = lab_status(entries)
    return out


def trends_markdown(t: Dict[str, Any]) -> str:
    out: List[str] = []
    if t.get("entries"):
        out.append(f"Check-ins: {t['entries']} total, {t['window_entries']} in the last {t['window_days']} days")
    else:
        out.append("No weigh-ins or check-ins logged yet.")
    w = t.get("weight")
    if w:
        if w["status"] != "ok":
            out.append(f"Weight trend: not enough data ({w['reason']})")
        else:
            line = (f"Weight trend: {w['kg_per_week']:+.2f} kg/week ({w['pct_per_week']:+.2f}% BW/week) "
                    f"over {w['span_days']} days, {w['start_kg']} -> {w['latest_kg']} kg")
            if "verdict" in w:
                line += f"; goal band {w['goal_band_pct'][0]}..{w['goal_band_pct'][1]}%: {w['verdict']}"
                if w["kcal_change"]:
                    line += f" -> suggest {w['kcal_change']:+d} kcal/day"
            out.append(line)
    if t.get("waist_cm_change") is not None:
        out.append(f"Waist change: {t['waist_cm_change']:+.1f} cm")
    for name, l in t.get("lifts", {}).items():
        state = "STALLED" if l["stalled"] else "progressing"
        out.append(f"Lift {name}: best {l['best_set']} on {l['best_date']} "
                   f"({l['days_since_best']} days ago, {state})")
    for key, lab in t.get("labs", {}).items():
        out.append(f"{key}: {lab['value']} on {lab['date']} ({lab['status'].replace('_', ' ')} {lab['reference']})"
                   + (f" {lab['action']}" if "action" in lab else ""))
    wb = t.get("wellbeing")
    if wb:
        parts = [label.format(wb[key]) for key, label in
                 (("sleep_h", "sleep {} h"), ("energy", "energy {}/5"), ("stress", "stress {}/5"))
                 if wb[key] is not None]
        if parts:
            out.append("Averages: " + ", ".join(parts)
                       + (" | sleep below 7 h" if wb["sleep_short"] else "")
                       + (" | stress high" if wb["stress_high"] else ""))
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="metabolift progress trends",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    pt = sub.add_parser("trends")
    pt.add_argument("--progress", required=True, metavar="FILE", help="get_progress result saved as JSON")
    pt.add_argument("--app-profile", metavar="FILE", help="get_profile result saved as JSON (goal, number-free mode)")
    pt.add_argument("--weeks", type=int, default=3)
    pt.add_argument("--goal", choices=list(GOAL_BANDS))
    pt.add_argument("--today", help=argparse.SUPPRESS)
    pt.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        progress = json.loads(Path(args.progress).read_text(encoding="utf-8"))
        goal, withheld = args.goal, False
        if args.app_profile:
            app = profile_io.load_app_profile(Path(args.app_profile))
            goal = goal or app["profile"].get("goal")
            withheld = app["numbers_withheld"]
        result = trends(entries_from_progress(progress), args.weeks, goal,
                        bests=_list(progress.get("bests"), "bests"),
                        today=_date(args.today) if args.today else None, numbers_withheld=withheld)
        print(json.dumps(result, indent=2) if args.json else trends_markdown(result))
        return 0
    except (ValueError, json.JSONDecodeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
