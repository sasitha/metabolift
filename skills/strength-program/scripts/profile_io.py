# Generated from scripts/profile_io.py by tools/build_skills.py. Edit the source, not this copy.
"""Load the user's profile from the metabolift app and convert it for the calculators.

The app (through the MCP tool get_profile) is the only source of the profile. Skills save the tool's
result as JSON and pass the file to the scripts, which use local snake_case field names internally.
contract/README.md describes both forms; to_wire() and from_wire() convert between them.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List


def load_app_profile(path: Path) -> Dict[str, Any]:
    """Reads a get_profile result (or a bare app profile) saved as JSON.

    Returns {"profile": <local snake_case profile>, "numbers_withheld": bool, "targets": dict | None}.
    numbers_withheld follows the server when present, else the shared safety rules.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("the profile file must hold a JSON object")
    wire = data.get("profile") if isinstance(data.get("profile"), dict) else data
    profile = from_wire(wire)
    withheld = data.get("numbersWithheld")
    if not isinstance(withheld, bool):
        withheld = profile_safety(profile)["numbers_withheld"]
    return {"profile": profile, "numbers_withheld": withheld or profile_safety(profile)["numbers_withheld"],
            "targets": data.get("targets") if isinstance(data.get("targets"), dict) else None}


def as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def flags(profile: Dict[str, Any]) -> List[str]:
    return [str(f).strip().lower() for f in as_list(profile.get("safety_flags"))]


# ---------- Wire contract (contract/profile.schema.json) ----------
# The backend stores the profile as camelCase JSON with its own goal,
# experience and sex values. See contract/README.md.

GOAL_TO_WIRE = {"lean_bulk": "muscle", "recomp": "recomp", "cut": "lose", "maintain": "maintain", "healthy": "healthy"}
EXPERIENCE_TO_WIRE = {"beginner": "new", "intermediate": "mid", "advanced": "adv"}
SEX_TO_WIRE = {"male": "m", "female": "f"}
KEY_TO_WIRE = {"days_per_week": "trainingDaysPerWeek"}
LOCAL_ONLY = {"name", "created", "updated"}  # never sent; the backend keeps firstName separately

SAFETY_FLAGS = ("insulin", "sulfonylurea", "heart", "kidney", "pregnancy", "under18", "disordered_eating")
NO_EATING_WINDOW_FLAGS = {"insulin", "sulfonylurea", "pregnancy", "disordered_eating"}


def _invert(d: Dict[str, str]) -> Dict[str, str]:
    return {v: k for k, v in d.items()}


def _camel(key: str) -> str:
    head, *rest = key.split("_")
    return head + "".join(part.title() for part in rest)


def _snake(key: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def to_wire(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Converts a local (snake_case) profile to the backend's wire format."""
    out: Dict[str, Any] = {}
    for key, value in profile.items():
        if key in LOCAL_ONLY:
            continue
        if key == "sex":
            out["sex"] = SEX_TO_WIRE.get(str(value or "").lower(), "x")
            continue
        if value is None or value == "":
            continue
        if key == "eating_window" and value is False:
            value = "off"  # the YAML subset reads a bare `off` as false
        if key == "goal":
            value = GOAL_TO_WIRE.get(value, value)
        elif key == "experience":
            value = EXPERIENCE_TO_WIRE.get(value, value)
        out[KEY_TO_WIRE.get(key, _camel(key))] = value
    if "mealPrep" in out:
        out["batchCook"] = out["mealPrep"] in ("batch", "mixed")
    return out


def from_wire(wire: Dict[str, Any]) -> Dict[str, Any]:
    """Converts a backend (camelCase) profile to the local snake_case form."""
    keys = _invert(KEY_TO_WIRE)
    out: Dict[str, Any] = {}
    for key, value in wire.items():
        if key == "batchCook":
            continue  # derived from meal_prep; used only when meal_prep is missing (below)
        if key == "sex":
            value = _invert(SEX_TO_WIRE).get(value)
        elif key == "goal":
            value = _invert(GOAL_TO_WIRE).get(value, value)
        elif key == "experience":
            value = _invert(EXPERIENCE_TO_WIRE).get(value, value)
        out[keys.get(key, _snake(key))] = value
    if "meal_prep" not in out and isinstance(wire.get("batchCook"), bool):
        out["meal_prep"] = "batch" if wire["batchCook"] else "daily"
    return out


def safety_state(
    age: Any = None,
    safety_flags: Any = None,
    nutrition_mode: Any = None,
    eating_window: Any = None,
) -> Dict[str, Any]:
    """The derived safety state from contract/README.md, shared with the backend.

    Returns sorted, de-duplicated flags, the effective nutrition mode, the
    effective eating window (None if none was set) and whether numbers are withheld.
    """
    fl = {str(f).strip().lower() for f in as_list(safety_flags) if str(f).strip()}
    if isinstance(age, (int, float)) and not isinstance(age, bool) and age < 18:
        fl.add("under18")
    mode = "general" if "disordered_eating" in fl or str(nutrition_mode or "").lower() == "general" else "numbers"
    window = "off" if eating_window is False else eating_window
    if window not in (None, "") and fl & NO_EATING_WINDOW_FLAGS:
        window = "off"
    return {
        "safety_flags": sorted(fl),
        "nutrition_mode": mode,
        "eating_window": window if window not in (None, "") else None,
        "numbers_withheld": "under18" in fl or mode == "general",
    }


def profile_safety(profile: Dict[str, Any]) -> Dict[str, Any]:
    """safety_state() for a local (snake_case) profile."""
    return safety_state(profile.get("age"), profile.get("safety_flags"),
                        profile.get("nutrition_mode"), profile.get("eating_window"))
