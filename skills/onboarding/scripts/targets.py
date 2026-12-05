#!/usr/bin/env python3
# Generated from scripts/targets.py by tools/build_skills.py. Edit the source, not this copy.
"""Daily nutrition targets: BMR, TDEE, calories for a goal, protein, fat, fibre.

Usage:
  python3 targets.py --app-profile /tmp/metabolift/profile.json --json   # get_profile result
  python3 targets.py --age 45 --sex female --height-cm 165 --weight-kg 68 \
                     --activity light --goal recomp

Exit codes: 0 ok, 2 bad input, 3 numbers withheld for safety (show general
guidance instead; the message on stderr says why).

Formulas (shown so a skill can explain them when the script can't run):
  BMR (Mifflin-St Jeor): 10*kg + 6.25*cm - 5*age + 5 (male) / -161 (female)
  TDEE = BMR * activity factor (1.2 / 1.375 / 1.55 / 1.725 / 1.9)
  Goal: cut -20%, recomp -5%, maintain and healthy 0%, lean_bulk +10%
  Protein 1.6-2.2 g/kg (ISSN); fibre max(25 g, 14 g per 1000 kcal);
  fat floor max(0.6 g/kg, 20% kcal); saturated fat < 10% kcal (WHO)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_io  # noqa: E402
import units  # noqa: E402

ACTIVITY = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}
GOAL_ADJUST = {"cut": -0.20, "recomp": -0.05, "maintain": 0.0, "healthy": 0.0, "lean_bulk": 0.10}
GLUCOSE_LOWERING_MEDS = ("insulin", "sulfonylurea")
MAX_DEFICIT_ON_GLUCOSE_MEDS = -0.10
KCAL_FLOOR = {"male": 1500, "female": 1200, None: 1350}
PROTEIN_G_PER_KG = (1.6, 2.2)
PROTEIN_PER_MEAL_G_PER_KG = 0.4
FIBRE_MIN_G = 25
FIBRE_G_PER_1000_KCAL = 14
FAT_MIN_G_PER_KG = 0.6
FAT_PCT = (0.25, 0.35)
SAT_FAT_MAX_PCT = 0.10
ADDED_SUGAR_MAX_PCT = 0.10
SODIUM_MAX_MG = 2000
CARB_RDA_G = 130
KCAL_TOLERANCE = 100


class SafetyBlock(Exception):
    """Raised when numeric targets must not be produced."""


def bmr_mifflin(weight_kg: float, height_cm: float, age: int, sex: Optional[str]) -> float:
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    if sex == "male":
        return base + 5
    if sex == "female":
        return base - 161
    return base - 78  # midpoint of the two sex constants


def default_activity(work_pattern: Optional[str], days_per_week: Optional[int]) -> str:
    """Estimate activity level from training days when the profile doesn't set one."""
    days = days_per_week or 0
    desk = (work_pattern or "desk").lower() in ("desk", "desk_job", "sedentary", "remote")
    levels = ["sedentary", "light", "moderate", "active", "very_active"]
    idx = 0 if days <= 1 else 1 if days <= 3 else 2 if days <= 5 else 3
    if not desk:
        idx = min(idx + 1, len(levels) - 1)
    return levels[idx]


def _norm_sex(sex: Optional[str]) -> Optional[str]:
    if not sex:
        return None
    s = str(sex).strip().lower()
    if s in ("m", "male", "man"):
        return "male"
    if s in ("f", "female", "woman"):
        return "female"
    return None


def compute(
    age: int,
    sex: Optional[str],
    height_cm: float,
    weight_kg: float,
    activity: str = "light",
    goal: str = "recomp",
    flags: Optional[List[str]] = None,
    nutrition_mode: Optional[str] = None,
) -> Dict[str, Any]:
    flags = [f.lower() for f in (flags or [])]
    warnings: List[str] = []

    if "disordered_eating" in flags or (nutrition_mode or "").lower() == "general":
        raise SafetyBlock(
            "Numeric calorie and macro targets are switched off for this profile "
            "(nutrition_mode: general). Give general, supportive guidance only."
        )
    if age < 18 or "under18" in flags:
        raise SafetyBlock(
            "Calorie targets are not set for people under 18. Give general healthy-eating "
            "and activity guidance and suggest involving a parent, GP or paediatric dietitian."
        )
    if not (120 <= height_cm <= 230):
        raise ValueError(f"height_cm {height_cm} is outside 120-230")
    if not (30 <= weight_kg <= 300):
        raise ValueError(f"weight_kg {weight_kg} is outside 30-300")
    if age > 100:
        raise ValueError(f"age {age} is outside 18-100")
    if activity not in ACTIVITY:
        raise ValueError(f"activity must be one of {', '.join(ACTIVITY)}")
    if goal not in GOAL_ADJUST:
        raise ValueError(f"goal must be one of {', '.join(GOAL_ADJUST)}")

    sex_n = _norm_sex(sex)
    if sex_n is None:
        warnings.append("Sex not specified: used the midpoint of the male and female BMR equations.")

    bmr = bmr_mifflin(weight_kg, height_cm, age, sex_n)
    tdee = bmr * ACTIVITY[activity]

    adjust = GOAL_ADJUST[goal]
    if "pregnancy" in flags and adjust < 0:
        adjust = 0.0
        warnings.append("Pregnancy: no calorie deficit. Energy needs should be set with your midwife or clinician.")
    if any(m in flags for m in GLUCOSE_LOWERING_MEDS):
        if adjust < MAX_DEFICIT_ON_GLUCOSE_MEDS:
            adjust = MAX_DEFICIT_ON_GLUCOSE_MEDS
        warnings.append(
            "Glucose-lowering medication (insulin or sulfonylurea): deficit capped at 10%. "
            "Diet changes can cause low blood sugar; agree changes and any medication "
            "adjustment with your clinician first."
        )

    kcal = tdee * (1 + adjust)
    floor = max(bmr, KCAL_FLOOR[sex_n])
    if kcal < floor:
        warnings.append(f"Calorie target raised to the safety floor of {round(floor, -1):.0f} kcal.")
        kcal = floor
    kcal = round(kcal, -1)

    height_m = height_cm / 100
    bmi = weight_kg / height_m ** 2
    ref_weight = weight_kg
    if bmi >= 30:
        ref_weight = 25 * height_m ** 2
        warnings.append(
            f"BMI {bmi:.1f}: protein is based on a reference weight of {ref_weight:.0f} kg "
            "(BMI 25 for your height) rather than total body weight."
        )

    protein: Optional[Dict[str, Any]]
    if "kidney" in flags:
        protein = None
        warnings.append(
            "Kidney disease: no protein target is set. Protein needs differ with kidney "
            "function; ask your nephrologist or a renal dietitian."
        )
    else:
        protein = {
            "min_g": round(PROTEIN_G_PER_KG[0] * ref_weight),
            "max_g": round(PROTEIN_G_PER_KG[1] * ref_weight),
            "per_meal_g": round(PROTEIN_PER_MEAL_G_PER_KG * ref_weight),
        }

    fat_min = round(max(FAT_MIN_G_PER_KG * weight_kg, 0.20 * kcal / 9))
    fat_range = (max(fat_min, round(FAT_PCT[0] * kcal / 9)), max(fat_min, round(FAT_PCT[1] * kcal / 9)))
    fat_mid = (fat_range[0] + fat_range[1]) / 2
    protein_mid = ((protein["min_g"] + protein["max_g"]) / 2) if protein else 0.8 * weight_kg
    carbs = round(max(0.0, (kcal - protein_mid * 4 - fat_mid * 9) / 4))
    if carbs < CARB_RDA_G:
        warnings.append(f"Carbohydrate estimate is below {CARB_RDA_G} g/day; keep carbs from whole-food sources.")

    return {
        "inputs": {
            "age": age, "sex": sex_n, "height_cm": round(height_cm, 1),
            "weight_kg": round(weight_kg, 1), "activity": activity, "goal": goal,
            "flags": flags,
        },
        "bmi": round(bmi, 1),
        "bmr_kcal": round(bmr),
        "tdee_kcal": round(tdee),
        "goal_adjustment_pct": round(adjust * 100),
        "kcal": {"target": int(kcal), "min": int(kcal - KCAL_TOLERANCE), "max": int(kcal + KCAL_TOLERANCE)},
        "protein": protein,
        "fat": {"min_g": fat_min, "range_g": list(fat_range), "sat_fat_max_g": round(SAT_FAT_MAX_PCT * kcal / 9)},
        "carbs_g": carbs,
        "fibre_min_g": max(FIBRE_MIN_G, round(FIBRE_G_PER_1000_KCAL * kcal / 1000)),
        "added_sugar_max_g": round(ADDED_SUGAR_MAX_PCT * kcal / 4),
        "sodium_max_mg": SODIUM_MAX_MG,
        "vegetable_servings_min": 2,
        "warnings": warnings,
    }


def from_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
    missing = [k for k in ("age", "height_cm", "weight_kg") if profile.get(k) in (None, "")]
    if missing:
        raise ValueError(f"profile is missing: {', '.join(missing)}")
    activity = profile.get("activity_level") or default_activity(
        profile.get("work_pattern"), profile.get("days_per_week")
    )
    return compute(
        age=int(profile["age"]),
        sex=profile.get("sex"),
        height_cm=float(profile["height_cm"]),
        weight_kg=float(profile["weight_kg"]),
        activity=str(activity),
        goal=str(profile.get("goal") or "recomp"),
        flags=profile_io.flags(profile),
        nutrition_mode=profile.get("nutrition_mode"),
    )


def to_markdown(t: Dict[str, Any], imperial: bool = False) -> str:
    i = t["inputs"]
    weight = f"{units.kg_to_lb(i['weight_kg']):.0f} lb" if imperial else f"{i['weight_kg']} kg"
    rows = [
        ("Calories", f"{t['kcal']['target']} kcal (audit range {t['kcal']['min']}-{t['kcal']['max']})"),
        ("Protein", f"{t['protein']['min_g']}-{t['protein']['max_g']} g/day, ~{t['protein']['per_meal_g']} g per meal"
         if t["protein"] else "Set with your clinician"),
        ("Fat", f"{t['fat']['range_g'][0]}-{t['fat']['range_g'][1]} g (floor {t['fat']['min_g']} g; saturated < {t['fat']['sat_fat_max_g']} g)"),
        ("Carbs", f"~{t['carbs_g']} g, mostly low-GI and high-fibre"),
        ("Fibre", f">= {t['fibre_min_g']} g"),
        ("Added sugar", f"< {t['added_sugar_max_g']} g"),
        ("Sodium", f"< {t['sodium_max_mg']} mg"),
        ("Vegetables", f">= {t['vegetable_servings_min']} servings/day"),
    ]
    out = [
        f"Basis: {i['age']} y, {i['sex'] or 'sex not specified'}, {weight}, activity {i['activity']}, goal {i['goal']}",
        f"BMR {t['bmr_kcal']} kcal -> TDEE {t['tdee_kcal']} kcal -> goal {t['goal_adjustment_pct']:+d}%",
        "",
        "| Target | Daily |",
        "|---|---|",
    ]
    out += [f"| {k} | {v} |" for k, v in rows]
    if t["warnings"]:
        out += ["", "Notes:"] + [f"- {w}" for w in t["warnings"]]
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="metabolift nutrition targets",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--app-profile", metavar="FILE", help="get_profile result saved as JSON (the user's app profile)")
    p.add_argument("--age", type=int)
    p.add_argument("--sex")
    p.add_argument("--height-cm", type=float)
    p.add_argument("--height", help="height in any format, e.g. 5ft10in or 178cm")
    p.add_argument("--weight-kg", type=float)
    p.add_argument("--weight-lb", type=float)
    p.add_argument("--activity", choices=list(ACTIVITY))
    p.add_argument("--goal", choices=list(GOAL_ADJUST))
    p.add_argument("--flags", default="", help="comma-separated safety flags")
    p.add_argument("--imperial", action="store_true", help="show weights in lb")
    p.add_argument("--json", action="store_true")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.app_profile:
            app = profile_io.load_app_profile(Path(args.app_profile))
            if app["numbers_withheld"]:
                raise SafetyBlock("Numbers are switched off for this profile (under 18, or number-free mode). "
                                  "Give general, supportive guidance only.")
            prof = app["profile"]
            imperial = args.imperial or str(prof.get("units", "")).lower() == "imperial"
            result = from_profile(prof)
        else:
            height = args.height_cm or (units.parse_height(args.height) if args.height else None)
            weight = args.weight_kg or (units.lb_to_kg(args.weight_lb) if args.weight_lb else None)
            if args.age is None or height is None or weight is None:
                print("error: need --app-profile, or --age, --height-cm/--height and --weight-kg/--weight-lb",
                      file=sys.stderr)
                return 2
            imperial = args.imperial
            result = compute(
                age=args.age, sex=args.sex, height_cm=height, weight_kg=weight,
                activity=args.activity or "light", goal=args.goal or "recomp",
                flags=[f.strip() for f in args.flags.split(",") if f.strip()],
            )
    except SafetyBlock as exc:
        print(f"withheld: {exc}", file=sys.stderr)
        return 3
    except (ValueError, FileNotFoundError) as exc:  # json.JSONDecodeError is a ValueError
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2) if args.json else to_markdown(result, imperial))
    return 0


if __name__ == "__main__":
    sys.exit(main())
