"""Find and parse metabolift profile and log files.

The profile is Markdown with a flat YAML frontmatter block. Only a small,
predictable subset of YAML is supported so this works with the Python
standard library alone:

    key: value          # str, int, float, true/false, or empty (None)
    key: [a, b, c]      # inline list of scalars
    # full-line comments

Lookup order: ./.metabolift/ (project-local override) then ~/.metabolift/.
Set METABOLIFT_HOME to override the home location (used in tests).
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROFILE_NAME = "profile.md"
LOG_NAME = "log.md"


def home_dir() -> Path:
    env = os.environ.get("METABOLIFT_HOME")
    return Path(env).expanduser() if env else Path.home() / ".metabolift"


def local_dir(cwd: Optional[Path] = None) -> Path:
    return (cwd or Path.cwd()) / ".metabolift"


def find_file(name: str, cwd: Optional[Path] = None) -> Optional[Path]:
    """Return the first existing file: project-local first, then home."""
    for base in (local_dir(cwd), home_dir()):
        candidate = base / name
        if candidate.is_file():
            return candidate
    return None


def data_dir(cwd: Optional[Path] = None) -> Path:
    """Directory new files are written to: local if it exists, else home."""
    local = local_dir(cwd)
    return local if local.is_dir() else home_dir()


def find_profile(cwd: Optional[Path] = None) -> Optional[Path]:
    return find_file(PROFILE_NAME, cwd)


def _scalar(raw: str) -> Any:
    s = raw.strip()
    if s == "" or s.lower() in ("null", "~", "none"):
        return None
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    low = s.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d+\.\d*|-?\.\d+", s):
        return float(s)
    return s


def _value(raw: str) -> Any:
    s = raw.strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_scalar(part) for part in inner.split(",") if part.strip()]
    return _scalar(s)


def split_frontmatter(text: str) -> Tuple[str, str]:
    """Return (frontmatter_text, body). Raises ValueError if absent."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("profile must start with a '---' frontmatter line")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:])
    raise ValueError("profile frontmatter is not closed with '---'")


def parse_frontmatter(text: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            raise ValueError(f"line {lineno}: expected 'key: value', got {line!r}")
        key, _, raw = stripped.partition(":")
        key = key.strip()
        if not re.fullmatch(r"[a-z][a-z0-9_]*", key):
            raise ValueError(f"line {lineno}: invalid key {key!r}")
        data[key] = _value(raw)
    return data


def load_profile(path: Path) -> Dict[str, Any]:
    front, _ = split_frontmatter(Path(path).read_text(encoding="utf-8"))
    return parse_frontmatter(front)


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
