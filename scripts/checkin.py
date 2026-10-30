#!/usr/bin/env python3
"""Progress log: append dated check-ins and compute trends.

Commands:
  python3 checkin.py add --weight-kg 81.2 --waist-cm 84 --energy 4 --sleep-h 7 \
      --stress 3 --lift "squat 80x5" --lift "bench press 60x8" --notes "..."
  python3 checkin.py trends [--weeks 3] [--goal cut | --profile [PATH]] [--json]

Log location: ./.metabolift/log.md if that folder exists, else ~/.metabolift/log.md
(override with --log). Lifts are "name WEIGHTxREPS" (or "name bwxREPS"), top set.

Rules (deterministic, explained in skills/progress-checkin/references/adjustment-rules.md):
  - Weight trend needs >= 3 weigh-ins spanning >= 10 days; otherwise no calorie change.
  - Trend is a least-squares slope, as % of body weight per week, compared to the goal band.
  - A lift is stalled when 2+ sessions in a row haven't beaten its best (Epley e1RM, or reps
    for bodyweight lifts).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_io  # noqa: E402
import units  # noqa: E402

LOG_HEADER = "# metabolift progress log\n\nOne section per check-in. Edit freely; keep the `- key: value` format.\n"
# Expected weekly change as % of body weight, (low, high).
GOAL_BANDS = {
    "cut": (-1.0, -0.25),
    "recomp": (-0.25, 0.25),
    "maintain": (-0.25, 0.25),
    "lean_bulk": (0.1, 0.5),
}
KCAL_STEP = 150
MIN_WEIGHINS = 3
MIN_SPAN_DAYS = 10
STALL_SESSIONS = 2
SLEEP_TARGET_H = 7
# Standard adult reference ranges (ADA). Used only to say in/out of range.
GLUCOSE_FASTING_MMOL = (3.9, 5.5)
HBA1C_PCT_MAX = 5.6

LIFT_RE = re.compile(r"^(?P<name>.*?)\s+(?P<w>bw|\d+(?:\.\d+)?)\s*x\s*(?P<r>\d+)(?:\s*x\s*\d+)?$", re.I)


def log_path(explicit: Optional[str] = None) -> Path:
    if explicit:
        return Path(explicit)
    return profile_io.find_file(profile_io.LOG_NAME) or profile_io.data_dir() / profile_io.LOG_NAME


def parse_lift(text: str) -> Dict[str, Any]:
    m = LIFT_RE.match(text.strip())
    if not m:
        raise ValueError(f"lift must look like 'squat 80x5' or 'pull-up bwx8', got {text!r}")
    w = m.group("w").lower()
    return {"name": m.group("name").strip().lower(), "weight": 0.0 if w == "bw" else float(w),
            "reps": int(m.group("r"))}


def lift_score(lift: Dict[str, Any]) -> float:
    if lift["weight"] <= 0:
        return float(lift["reps"])
    return lift["weight"] * (1 + lift["reps"] / 30)  # Epley


def parse_log(text: str) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, Any]] = None
    for line in text.splitlines():
        h = re.match(r"^##\s+(\d{4}-\d{2}-\d{2})\s*$", line)
        if h:
            cur = {"date": h.group(1)}
            entries.append(cur)
            continue
        b = re.match(r"^-\s+([a-z0-9_]+):\s*(.*)$", line)
        if b and cur is not None:
            key, val = b.group(1), b.group(2).strip()
            if key == "lifts":
                cur["lifts"] = [parse_lift(x) for x in val.split(";") if x.strip()]
            elif val:
                cur[key] = profile_io._scalar(val)
    entries.sort(key=lambda e: e["date"])
    return entries


def format_entry(entry: Dict[str, Any]) -> str:
    lines = [f"## {entry['date']}"]
    for key in ("weight_kg", "waist_cm", "energy", "sleep_h", "stress",
                "fasting_glucose_mmol", "hba1c_pct"):
        if entry.get(key) is not None:
            lines.append(f"- {key}: {entry[key]}")
    if entry.get("lifts"):
        lifts = "; ".join(
            f"{l['name']} {'bw' if l['weight'] <= 0 else ('%g' % l['weight'])}x{l['reps']}" for l in entry["lifts"])
        lines.append(f"- lifts: {lifts}")
    if entry.get("notes"):
        lines.append(f"- notes: {entry['notes']}")
    return "\n".join(lines) + "\n"


def append_entry(path: Path, entry: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8") if path.exists() else LOG_HEADER
    if not existing.endswith("\n"):
        existing += "\n"
    path.write_text(existing + "\n" + format_entry(entry), encoding="utf-8")


def _date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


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


def lift_trends(entries: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    history: Dict[str, List[float]] = {}
    for e in entries:
        for l in e.get("lifts", []):
            history.setdefault(l["name"], []).append(lift_score(l))
    out = {}
    for name, scores in history.items():
        best_idx = max(range(len(scores)), key=lambda i: (scores[i], -i))
        since = len(scores) - 1 - best_idx
        out[name] = {"sessions": len(scores), "best": round(scores[best_idx], 1),
                     "latest": round(scores[-1], 1), "sessions_since_best": since,
                     "stalled": since >= STALL_SESSIONS}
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


def trends(entries: List[Dict[str, Any]], weeks: int = 3, goal: Optional[str] = None) -> Dict[str, Any]:
    if not entries:
        return {"entries": 0, "window_days": weeks * 7}
    end = _date(entries[-1]["date"])
    start = end - dt.timedelta(days=weeks * 7)
    window = [e for e in entries if _date(e["date"]) >= start]
    waists = [(e["date"], float(e["waist_cm"])) for e in window if e.get("waist_cm") is not None]
    return {
        "entries": len(entries),
        "window_entries": len(window),
        "window_days": weeks * 7,
        "goal": goal,
        "weight": weight_trend(window, goal),
        "waist_cm_change": round(waists[-1][1] - waists[0][1], 1) if len(waists) >= 2 else None,
        "lifts": lift_trends(entries),
        "labs": lab_status(entries),
        "wellbeing": wellbeing(window),
    }


def trends_markdown(t: Dict[str, Any]) -> str:
    if not t.get("entries"):
        return "No check-ins logged yet."
    w = t["weight"]
    out = [f"Check-ins: {t['entries']} total, {t['window_entries']} in the last {t['window_days']} days"]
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
    if t["waist_cm_change"] is not None:
        out.append(f"Waist change: {t['waist_cm_change']:+.1f} cm")
    for name, l in t["lifts"].items():
        state = "STALLED" if l["stalled"] else "progressing"
        out.append(f"Lift {name}: best {l['best']}, latest {l['latest']}, "
                   f"{l['sessions_since_best']} session(s) since best ({state})")
    for key, lab in t["labs"].items():
        out.append(f"{key}: {lab['value']} on {lab['date']} ({lab['status'].replace('_', ' ')} {lab['reference']})"
                   + (f" {lab['action']}" if "action" in lab else ""))
    wb = t["wellbeing"]
    parts = [label.format(wb[key]) for key, label in
             (("sleep_h", "sleep {} h"), ("energy", "energy {}/5"), ("stress", "stress {}/5"))
             if wb[key] is not None]
    if parts:
        out.append("Averages: " + ", ".join(parts)
                   + (" | sleep below 7 h" if wb["sleep_short"] else "")
                   + (" | stress high" if wb["stress_high"] else ""))
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="metabolift check-ins",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--log")
    sub = p.add_subparsers(dest="cmd", required=True)
    pa = sub.add_parser("add")
    pa.add_argument("--date", default=dt.date.today().isoformat())
    pa.add_argument("--weight-kg", type=float)
    pa.add_argument("--weight-lb", type=float)
    pa.add_argument("--waist-cm", type=float)
    pa.add_argument("--waist-in", type=float)
    pa.add_argument("--energy", type=int, choices=range(1, 6))
    pa.add_argument("--sleep-h", type=float)
    pa.add_argument("--stress", type=int, choices=range(1, 6))
    pa.add_argument("--glucose-mmol", type=float, help="fasting glucose, mmol/L")
    pa.add_argument("--glucose-mgdl", type=float, help="fasting glucose, mg/dL")
    pa.add_argument("--hba1c", type=float, help="HbA1c, %%")
    pa.add_argument("--lift", action="append", default=[])
    pa.add_argument("--notes")
    pt = sub.add_parser("trends")
    pt.add_argument("--weeks", type=int, default=3)
    pt.add_argument("--goal", choices=list(GOAL_BANDS))
    pt.add_argument("--profile", nargs="?", const="auto")
    pt.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    path = log_path(args.log)
    try:
        if args.cmd == "add":
            _date(args.date)
            weight = args.weight_kg or (round(units.lb_to_kg(args.weight_lb), 1) if args.weight_lb else None)
            waist = args.waist_cm or (round(units.in_to_cm(args.waist_in), 1) if args.waist_in else None)
            glucose = args.glucose_mmol or (round(args.glucose_mgdl / units.MGDL_PER_MMOL_GLUCOSE, 1)
                                            if args.glucose_mgdl else None)
            entry = {"date": args.date, "weight_kg": weight, "waist_cm": waist, "energy": args.energy,
                     "sleep_h": args.sleep_h, "stress": args.stress, "fasting_glucose_mmol": glucose,
                     "hba1c_pct": args.hba1c, "lifts": [parse_lift(l) for l in args.lift],
                     "notes": args.notes}
            append_entry(path, entry)
            print(f"Logged {args.date} to {path}")
            return 0
        goal = args.goal
        if not goal and args.profile:
            ppath = profile_io.find_profile() if args.profile == "auto" else Path(args.profile)
            if ppath and Path(ppath).is_file():
                prof = profile_io.load_profile(ppath)
                goal = prof.get("goal")
                if str(prof.get("nutrition_mode", "")).lower() == "general" or \
                        "disordered_eating" in profile_io.flags(prof):
                    print("withheld: weight trends are off for this profile (nutrition_mode: general).",
                          file=sys.stderr)
                    return 3
        entries = parse_log(path.read_text(encoding="utf-8")) if path.exists() else []
        result = trends(entries, args.weeks, goal)
        print(json.dumps(result, indent=2) if args.json else trends_markdown(result))
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
