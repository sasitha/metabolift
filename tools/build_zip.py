#!/usr/bin/env python3
"""Build dist/metabolift.zip for uploading in the Claude app (Customize > Plugins > Upload plugin).

The archive holds only what the plugin needs at run time: the manifest, the MCP server config,
the (self-contained) skills, the coach agent, and the licence and disclaimer. Tests, evals, tools,
docs and the shared/ + scripts/ sources stay out (each skill already carries its own copies).

  python3 tools/build_zip.py [--out dist/metabolift.zip]
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE = [".claude-plugin/plugin.json", ".claude-plugin/icon.png", ".mcp.json", "skills", "agents",
           "README.md", "LICENSE", "DISCLAIMER.md"]
SKIP = {".DS_Store", "__pycache__"}

sys.path.insert(0, str(ROOT / "tools"))
import build_skills  # noqa: E402


def files() -> list[Path]:
    out: list[Path] = []
    for item in INCLUDE:
        path = ROOT / item
        if path.is_file():
            out.append(path)
        elif path.is_dir():
            out.extend(p for p in sorted(path.rglob("*")) if p.is_file() and not SKIP & set(p.parts) and p.suffix != ".pyc")
    return out


def build(out: Path) -> list[str]:
    if build_skills.main(["--check"]) != 0:
        raise SystemExit("skill copies are out of date: run python3 tools/build_skills.py first")
    out.parent.mkdir(parents=True, exist_ok=True)
    names = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files():
            name = f.relative_to(ROOT).as_posix()
            z.write(f, name)
            names.append(name)
    return names


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=str(ROOT / "dist" / "metabolift.zip"))
    args = p.parse_args(argv)
    names = build(Path(args.out))
    print(f"wrote {args.out} ({len(names)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
