#!/usr/bin/env python3
"""Copy shared docs and scripts into each skill, so every skill folder is self-contained.

In claude.ai chat only the skill's own folder is copied into the code sandbox (there is no plugin
root), so each skill carries what it uses:
  shared/*.md      -> skills/<name>/references/shared/
  scripts/<x>.py   -> skills/<name>/scripts/      (the scripts that skill needs)

shared/ and scripts/ stay the single source. The copies are generated: edit the source and run
  python3 tools/build_skills.py            # write the copies
  python3 tools/build_skills.py --check    # CI: fail if a copy is out of date
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ["connect.md", "safety.md", "profile-schema.md", "formulas.md", "sources.md"]
SCRIPTS = {
    "onboarding": ["profile_io.py", "units.py", "targets.py"],
    "meal-planner": ["profile_io.py", "units.py", "targets.py", "macros.py"],
    "strength-program": ["profile_io.py", "units.py"],
    "progress-checkin": ["profile_io.py", "units.py", "targets.py", "checkin.py"],
}


def _generated(src: Path) -> str:
    text = src.read_text(encoding="utf-8")
    rel = src.relative_to(ROOT).as_posix()
    if src.suffix == ".md":
        return f"<!-- Generated from {rel} by tools/build_skills.py. Edit the source, not this copy. -->\n{text}"
    note = f"# Generated from {rel} by tools/build_skills.py. Edit the source, not this copy.\n"
    if text.startswith("#!"):
        first, rest = text.split("\n", 1)
        return f"{first}\n{note}{rest}"
    return note + text


def expected() -> dict[Path, str]:
    out: dict[Path, str] = {}
    for skill, scripts in SCRIPTS.items():
        base = ROOT / "skills" / skill
        for name in SHARED:
            out[base / "references" / "shared" / name] = _generated(ROOT / "shared" / name)
        for name in scripts:
            out[base / "scripts" / name] = _generated(ROOT / "scripts" / name)
    return out


def generated_dirs() -> list[Path]:
    return [ROOT / "skills" / s / sub for s in SCRIPTS for sub in ("references/shared", "scripts")]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="fail if any copy is missing, stale or extra")
    args = p.parse_args(argv)

    want = expected()
    existing = {f for d in generated_dirs() if d.is_dir() for f in d.iterdir() if f.is_file() and f.name != ".DS_Store"}
    stale = [f for f, text in want.items() if not f.is_file() or f.read_text(encoding="utf-8") != text]
    extra = sorted(existing - set(want))

    if args.check:
        problems = [f"out of date: {f.relative_to(ROOT)}" for f in stale] + [f"not generated: {f.relative_to(ROOT)}" for f in extra]
        if problems:
            print("\n".join(problems) + "\nRun: python3 tools/build_skills.py", file=sys.stderr)
            return 1
        print(f"{len(want)} skill copies in sync")
        return 0

    for f in stale:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(want[f], encoding="utf-8")
        if f.suffix == ".py":
            f.chmod(0o755)
    for f in extra:
        f.unlink()
    print(f"wrote {len(stale)}, removed {len(extra)}, {len(want)} copies in total")
    return 0


if __name__ == "__main__":
    sys.exit(main())
