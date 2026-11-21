#!/usr/bin/env python3
# Generated from scripts/units.py by tools/build_skills.py. Edit the source, not this copy.
"""Metric/imperial conversions.

CLI:  python3 units.py <value> <from_unit> <to_unit>
      python3 units.py 170 lb kg      ->  77.1
      python3 units.py 5ft10in cm     ->  177.8
Units: kg, lb, g, oz, cm, in, ft, m, ml, cup, tbsp, tsp, l, floz, kcal, kj,
       mmol (glucose mmol/L), mgdl (glucose mg/dL)
"""
from __future__ import annotations

import re
import sys

KG_PER_LB = 0.45359237
G_PER_OZ = 28.349523125
CM_PER_IN = 2.54
ML_PER_CUP = 240.0  # US legal cup, the usual nutrition-label cup
ML_PER_TBSP = 15.0
ML_PER_TSP = 5.0
ML_PER_FLOZ = 29.5735
KJ_PER_KCAL = 4.184
MGDL_PER_MMOL_GLUCOSE = 18.0

# Each unit maps to (dimension, factor to the base unit of that dimension).
_UNITS = {
    "kg": ("mass", 1000.0), "g": ("mass", 1.0), "lb": ("mass", KG_PER_LB * 1000),
    "oz": ("mass", G_PER_OZ),
    "cm": ("length", 1.0), "m": ("length", 100.0), "in": ("length", CM_PER_IN),
    "ft": ("length", CM_PER_IN * 12),
    "ml": ("volume", 1.0), "l": ("volume", 1000.0), "cup": ("volume", ML_PER_CUP),
    "tbsp": ("volume", ML_PER_TBSP), "tsp": ("volume", ML_PER_TSP),
    "floz": ("volume", ML_PER_FLOZ),
    "kcal": ("energy", 1.0), "kj": ("energy", 1 / KJ_PER_KCAL),
    "mmol": ("glucose", 1.0), "mgdl": ("glucose", 1 / MGDL_PER_MMOL_GLUCOSE),
}


def kg_to_lb(kg: float) -> float:
    return kg / KG_PER_LB


def lb_to_kg(lb: float) -> float:
    return lb * KG_PER_LB


def cm_to_in(cm: float) -> float:
    return cm / CM_PER_IN


def in_to_cm(inches: float) -> float:
    return inches * CM_PER_IN


def ft_in_to_cm(feet: float, inches: float = 0.0) -> float:
    return in_to_cm(feet * 12 + inches)


def cm_to_ft_in(cm: float) -> tuple:
    total = cm_to_in(cm)
    feet = int(total // 12)
    inches = round(total - feet * 12, 1)
    if inches >= 12:
        feet, inches = feet + 1, 0.0
    return feet, inches


def convert(value: float, from_unit: str, to_unit: str) -> float:
    f, t = from_unit.lower(), to_unit.lower()
    if f not in _UNITS or t not in _UNITS:
        raise ValueError(f"unknown unit: {from_unit if f not in _UNITS else to_unit}")
    fdim, ffac = _UNITS[f]
    tdim, tfac = _UNITS[t]
    if fdim != tdim:
        raise ValueError(f"cannot convert {fdim} ({from_unit}) to {tdim} ({to_unit})")
    return value * ffac / tfac


def parse_height(text: str) -> float:
    """Parse '178', '178cm', '1.78m', 5'10\"', '5ft10in', '5 ft 10' into cm."""
    s = text.strip().lower().replace(" ", "")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(?:ft|')(?:(\d+(?:\.\d+)?)(?:in|\"|'')?)?", s)
    if m:
        return ft_in_to_cm(float(m.group(1)), float(m.group(2) or 0))
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(cm|m|in)?", s)
    if m:
        num, unit = float(m.group(1)), m.group(2) or "cm"
        return convert(num, unit, "cm")
    raise ValueError(f"cannot parse height: {text!r}")


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    raw, from_unit, to_unit = args
    try:
        if re.search(r"ft|'", raw):
            value = parse_height(raw)
            from_unit = "cm"
        else:
            value = float(raw)
        result = convert(value, from_unit, to_unit)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if to_unit.lower() == "ft":
        feet, inches = cm_to_ft_in(convert(result, "ft", "cm"))
        print(f"{feet} ft {inches} in")
    else:
        print(f"{result:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
