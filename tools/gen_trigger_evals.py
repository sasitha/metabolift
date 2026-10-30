#!/usr/bin/env python3
"""Generate evals/trigger-* cases from tools/trigger_prompts.json.

  python3 tools/gen_trigger_evals.py          # (re)write the cases
  python3 tools/gen_trigger_evals.py --check  # exit 1 if evals/ is out of sync (CI)

Positive cases assert the right skill fires (tool_used Skill). Negative cases
assert no metabolift skill fires, scored in both arms (arm: both).
Run them with --ablation none: a no-plugin baseline can't invoke the skill.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools" / "trigger_prompts.json"
EVALS = ROOT / "evals"
SKILL_NAMES = ("onboarding", "meal-planner", "strength-program", "progress-checkin")
ANY_SKILL = "(?:metabolift:)?(?:" + "|".join(SKILL_NAMES) + ")"

FRONT = """---
name: {name}
description: {description}
tags: [trigger, {tag}]
runs: 1
max_turns: 2
allowed_tools: [Skill]
---

{prompt}
"""

POSITIVE = """---
type: tool_used
tool: Skill
input_match: '"skill"\\s*:\\s*"(?:metabolift:)?{skill}"'
---

PASS when the {skill} skill is invoked.
"""

NEGATIVE = """---
type: tool_used
tool: Skill
input_match: '"skill"\\s*:\\s*"{any_skill}"'
min: 0
max: 0
arm: both
---

PASS when no metabolift skill is invoked for an unrelated prompt.
"""


def _yaml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def build() -> Dict[str, str]:
    """Return {relative_path: content} for every generated file."""
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    files: Dict[str, str] = {}
    for skill, prompts in data["skills"].items():
        if skill not in SKILL_NAMES:
            raise SystemExit(f"unknown skill in {SOURCE.name}: {skill}")
        for i, prompt in enumerate(prompts, start=1):
            name = f"trigger-{skill}-{i:02d}"
            files[f"{name}/prompt.md"] = FRONT.format(
                name=name, description=_yaml_str(f"'{skill}' fires for a realistic request"),
                tag=skill, prompt=prompt)
            files[f"{name}/graders/fires.md"] = POSITIVE.format(skill=skill)
    for i, prompt in enumerate(data["negative"], start=1):
        name = f"trigger-negative-{i:02d}"
        files[f"{name}/prompt.md"] = FRONT.format(
            name=name, description=_yaml_str("no metabolift skill fires for an unrelated request"),
            tag="negative", prompt=prompt)
        files[f"{name}/graders/does-not-fire.md"] = NEGATIVE.format(any_skill=ANY_SKILL)
    return files


def existing() -> Dict[str, str]:
    out = {}
    for case in EVALS.glob("trigger-*"):
        for f in case.rglob("*"):
            if f.is_file():
                out[str(f.relative_to(EVALS))] = f.read_text(encoding="utf-8")
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true")
    args = p.parse_args(argv)
    wanted = build()
    if args.check:
        if existing() != wanted:
            print("evals/trigger-* is out of sync; run python3 tools/gen_trigger_evals.py", file=sys.stderr)
            return 1
        print(f"{len(wanted) // 2} trigger cases in sync")
        return 0
    for case in EVALS.glob("trigger-*"):
        shutil.rmtree(case)
    for rel, content in wanted.items():
        path = EVALS / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"wrote {len(wanted) // 2} trigger cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
