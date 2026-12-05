#!/usr/bin/env python3
# Generated from scripts/macros.py by tools/build_skills.py. Edit the source, not this copy.
"""Macro sums, daily audits and grocery lists for metabolift meal plans.

Commands:
  python3 macros.py list [--diet vegetarian] [--cuisine thai] [--meal breakfast]
                         [--batch] [--exclude peanut,shellfish]
  python3 macros.py show <recipe-id> [--servings 2]
  python3 macros.py audit plan.json [--app-profile profile.json | --targets targets.json] [--json]
  python3 macros.py grocery plan.json

plan.json:
  {"days": [{"day": "Mon", "items": [
      {"slot": "breakfast", "recipe": "overnight-oats-berries", "servings": 1},
      {"slot": "snack", "name": "Whey shake", "macros": {"protein": 24, "carbs": 3, "fat": 2}}
  ]}]}

Ad-hoc items need protein/carbs/fat; fibre, sat_fat and kcal are optional
(kcal defaults to 4/4/9). Exit codes: 0 ok, 2 bad input, 3 targets withheld.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_io  # noqa: E402
import targets as targets_mod  # noqa: E402

# The recipe data sits next to the script in a skill (skills/meal-planner/scripts -> ../references),
# or under skills/ when run from the repo's scripts/ folder.
_RECIPE_CANDIDATES = (
    HERE.parent / "references" / "recipes.json",
    HERE.parent / "skills" / "meal-planner" / "references" / "recipes.json",
)
RECIPES_PATH = next((c for c in _RECIPE_CANDIDATES if c.is_file()), _RECIPE_CANDIDATES[-1])
FIELDS = ("protein", "carbs", "fat", "sat_fat", "fibre", "kcal")
DIET_RANK = {"vegan": 0, "vegetarian": 1, "pescatarian": 2, "omnivore": 3}
SECTIONS = OrderedDict([
    ("proteins", "Proteins"),
    ("produce", "Produce"),
    ("dairy-eggs", "Dairy & eggs"),
    ("pantry", "Pantry & dry goods"),
    ("frozen", "Frozen"),
    ("condiments", "Condiments, sauces & spices"),
])


def load_recipes(path: Path = RECIPES_PATH) -> Dict[str, Dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {r["id"]: r for r in data["recipes"]}


def kcal_from(m: Dict[str, float]) -> float:
    return 4 * m.get("protein", 0) + 4 * m.get("carbs", 0) + 9 * m.get("fat", 0)


def item_macros(item: Dict[str, Any], recipes: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    servings = float(item.get("servings", 1))
    if "recipe" in item:
        rid = item["recipe"]
        if rid not in recipes:
            raise ValueError(f"unknown recipe id: {rid!r} (run `macros.py list`)")
        base = recipes[rid]["macros"]
    elif "macros" in item:
        base = dict(item["macros"])
        missing = [k for k in ("protein", "carbs", "fat") if k not in base]
        if missing:
            raise ValueError(f"item {item.get('name', '?')!r} is missing {', '.join(missing)}")
        base.setdefault("kcal", kcal_from(base))
    else:
        raise ValueError(f"item needs 'recipe' or 'macros': {item}")
    return {k: float(base.get(k, 0)) * servings for k in FIELDS}


def item_name(item: Dict[str, Any], recipes: Dict[str, Dict[str, Any]]) -> str:
    if "recipe" in item and item["recipe"] in recipes:
        return recipes[item["recipe"]]["name"]
    return str(item.get("name", "item"))


def day_totals(day: Dict[str, Any], recipes: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
    total = {k: 0.0 for k in FIELDS}
    for item in day.get("items", []):
        for k, v in item_macros(item, recipes).items():
            total[k] += v
    return total


def flags_for(total: Dict[str, float], t: Optional[Dict[str, Any]]) -> List[str]:
    if not t:
        return []
    out = []
    if t.get("protein") and total["protein"] < t["protein"]["min_g"]:
        out.append(f"protein {total['protein']:.0f} < {t['protein']['min_g']} g")
    if total["kcal"] < t["kcal"]["min"]:
        out.append(f"kcal {total['kcal']:.0f} < {t['kcal']['min']}")
    if total["kcal"] > t["kcal"]["max"]:
        out.append(f"kcal {total['kcal']:.0f} > {t['kcal']['max']}")
    if total["fibre"] < t["fibre_min_g"]:
        out.append(f"fibre {total['fibre']:.0f} < {t['fibre_min_g']} g")
    if total["fat"] < t["fat"]["min_g"]:
        out.append(f"fat {total['fat']:.0f} < {t['fat']['min_g']} g")
    if total["sat_fat"] > t["fat"]["sat_fat_max_g"]:
        out.append(f"sat fat {total['sat_fat']:.0f} > {t['fat']['sat_fat_max_g']} g")
    return out


def audit(plan: Dict[str, Any], recipes: Dict[str, Dict[str, Any]],
          t: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    days = plan.get("days") or []
    if not days:
        raise ValueError("plan has no days")
    rows = []
    for d in days:
        total = day_totals(d, recipes)
        rows.append({"day": d.get("day", f"Day {len(rows) + 1}"),
                     "totals": {k: round(v, 1) for k, v in total.items()},
                     "flags": flags_for(total, t)})
    avg = {k: round(sum(r["totals"][k] for r in rows) / len(rows), 1) for k in FIELDS}
    return {"days": rows, "average": avg, "average_flags": flags_for(avg, t),
            "days_flagged": sum(1 for r in rows if r["flags"])}


def audit_markdown(result: Dict[str, Any]) -> str:
    out = ["| Day | Protein (g) | Carbs (g) | Fat (g) | Fibre (g) | kcal | Flags |",
           "|---|---|---|---|---|---|---|"]

    def row(label: str, tot: Dict[str, float], flags: List[str], bold: bool = False) -> str:
        cells = [f"{tot[k]:.0f}" for k in ("protein", "carbs", "fat", "fibre", "kcal")]
        if bold:
            label, cells = f"**{label}**", [f"**{c}**" for c in cells]
        return f"| {label} | " + " | ".join(cells) + f" | {'; '.join(flags) or 'ok'} |"

    for r in result["days"]:
        out.append(row(r["day"], r["totals"], r["flags"]))
    out.append(row("Weekly avg", result["average"], result["average_flags"], bold=True))
    return "\n".join(out)


def _round_qty(qty: float, unit: str) -> float:
    if unit in ("g", "ml"):
        step = 10 if qty >= 100 else 5
        return max(step, math.ceil(qty / step) * step)
    if unit in ("pc", "x"):
        return math.ceil(qty - 1e-9)  # whole items
    return math.ceil(qty * 2 - 1e-9) / 2  # cloves, tbsp, tsp, bunches: round up to a half


def grocery(plan: Dict[str, Any], recipes: Dict[str, Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    acc: Dict[tuple, float] = {}
    sections: Dict[tuple, str] = {}
    other: List[str] = []
    for d in plan.get("days", []):
        for item in d.get("items", []):
            if "recipe" not in item:
                other.append(str(item.get("name", "item")))
                continue
            r = recipes.get(item["recipe"])
            if r is None:
                raise ValueError(f"unknown recipe id: {item['recipe']!r}")
            scale = float(item.get("servings", 1)) / float(r["serves"])
            for ing in r["ingredients"]:
                key = (ing["item"].lower(), ing.get("unit", ""))
                acc[key] = acc.get(key, 0.0) + float(ing.get("qty", 0)) * scale
                sections[key] = ing.get("section", "pantry")
    grouped: Dict[str, List[Dict[str, Any]]] = OrderedDict((s, []) for s in SECTIONS)
    for key in sorted(acc):
        name, unit = key
        grouped.setdefault(sections[key], []).append(
            {"item": name, "qty": _round_qty(acc[key], unit), "unit": unit})
    if other:
        grouped["other"] = [{"item": n, "qty": c, "unit": "x"}
                            for n, c in sorted({n: other.count(n) for n in other}.items())]
    return OrderedDict((k, v) for k, v in grouped.items() if v)


def grocery_markdown(groups: Dict[str, List[Dict[str, Any]]]) -> str:
    out = []
    for section, items in groups.items():
        out.append(f"### {SECTIONS.get(section, 'Other')}")
        for i in items:
            qty = int(i["qty"]) if float(i["qty"]).is_integer() else i["qty"]
            if i["unit"] == "x":
                text = f"{qty}x"
            elif i["unit"] in ("pc", ""):
                text = f"{qty}"
            else:
                text = f"{qty} {i['unit']}"
            out.append(f"- {i['item']}: {text}")
        out.append("")
    return "\n".join(out).rstrip()


def list_recipes(recipes: Dict[str, Dict[str, Any]], diet: Optional[str] = None,
                 cuisine: Optional[str] = None, meal: Optional[str] = None,
                 batch: bool = False, exclude: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    out = []
    for r in recipes.values():
        if diet and DIET_RANK[r["diet"]] > DIET_RANK[diet]:
            continue
        if cuisine and r["cuisine"] != cuisine:
            continue
        if meal and meal not in r["meal"]:
            continue
        if batch and not r["batch"]:
            continue
        if exclude and set(a.lower() for a in exclude) & set(r.get("allergens", [])):
            continue
        out.append(r)
    return out


def _load_targets(args) -> Optional[Dict[str, Any]]:
    if args.targets:
        return json.loads(Path(args.targets).read_text(encoding="utf-8"))
    if args.app_profile:
        app = profile_io.load_app_profile(Path(args.app_profile))
        if app["numbers_withheld"]:
            raise targets_mod.SafetyBlock("Numbers are switched off for this profile: no macro audit.")
        return targets_mod.from_profile(app["profile"])
    return None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="metabolift macro tools",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--recipes", default=str(RECIPES_PATH), help=argparse.SUPPRESS)
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("list")
    pl.add_argument("--diet", choices=list(DIET_RANK))
    pl.add_argument("--cuisine")
    pl.add_argument("--meal", choices=["breakfast", "lunch", "dinner", "snack"])
    pl.add_argument("--batch", action="store_true")
    pl.add_argument("--exclude", default="", help="comma-separated allergens to exclude")

    ps = sub.add_parser("show")
    ps.add_argument("recipe")
    ps.add_argument("--servings", type=float, default=1)

    pa = sub.add_parser("audit")
    pa.add_argument("plan")
    pa.add_argument("--app-profile", metavar="FILE", help="get_profile result saved as JSON")
    pa.add_argument("--targets")
    pa.add_argument("--json", action="store_true")

    pg = sub.add_parser("grocery")
    pg.add_argument("plan")
    pg.add_argument("--json", action="store_true")

    args = p.parse_args(argv)
    try:
        recipes = load_recipes(Path(args.recipes))
        if args.cmd == "list":
            rows = list_recipes(recipes, args.diet, args.cuisine, args.meal, args.batch,
                                [a.strip() for a in args.exclude.split(",") if a.strip()])
            print("| id | name | cuisine | meals | diet | P/C/F/fibre g | kcal | batch |")
            print("|---|---|---|---|---|---|---|---|")
            for r in rows:
                m = r["macros"]
                print(f"| {r['id']} | {r['name']} | {r['cuisine']} | {', '.join(r['meal'])} | {r['diet']} | "
                      f"{m['protein']}/{m['carbs']}/{m['fat']}/{m['fibre']} | {m['kcal']} | "
                      f"{'yes' if r['batch'] else 'no'} |")
            return 0
        if args.cmd == "show":
            m = item_macros({"recipe": args.recipe, "servings": args.servings}, recipes)
            print(json.dumps({"recipe": args.recipe, "servings": args.servings,
                              "macros": {k: round(v, 1) for k, v in m.items()}}, indent=2))
            return 0
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        if args.cmd == "grocery":
            groups = grocery(plan, recipes)
            print(json.dumps(groups, indent=2) if args.json else grocery_markdown(groups))
            return 0
        try:
            t = _load_targets(args)
        except targets_mod.SafetyBlock as exc:
            print(f"withheld: {exc}", file=sys.stderr)
            return 3
        result = audit(plan, recipes, t)
        print(json.dumps(result, indent=2) if args.json else audit_markdown(result))
        return 0
    except (ValueError, KeyError, json.JSONDecodeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
