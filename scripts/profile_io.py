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
