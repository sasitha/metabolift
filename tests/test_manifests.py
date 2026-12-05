import json
import re
import unittest
from pathlib import Path

from helpers import ROOT, read_frontmatter

PLUGIN = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
MARKET = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
SKILLS = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
# Fields a claude.ai skill upload accepts; staying inside them keeps skills portable.
PORTABLE_SKILL_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


class TestManifests(unittest.TestCase):
    def test_plugin_manifest(self):
        self.assertEqual(PLUGIN["name"], "metabolift")
        self.assertRegex(PLUGIN["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(PLUGIN["license"], "MIT")
        self.assertTrue(PLUGIN["description"])
        self.assertIn("name", PLUGIN["author"])

    def test_only_manifests_in_claude_plugin_dir(self):
        names = {p.name for p in (ROOT / ".claude-plugin").iterdir()}
        self.assertTrue(names <= {"plugin.json", "marketplace.json", "icon.png"}, names)

    def test_marketplace(self):
        for key in ("name", "owner", "plugins"):
            self.assertIn(key, MARKET)
        self.assertEqual([e["name"] for e in MARKET["plugins"]], ["metabolift"])
        entry = MARKET["plugins"][0]
        self.assertEqual(entry["source"], "./")
        self.assertNotIn("version", entry, "version belongs in plugin.json only")

    def test_privacy_policy_link(self):
        """Plugins that connect to a remote server need one for listings."""
        self.assertIn("privacyPolicyUrl", PLUGIN)

    def test_version_matches_changelog(self):
        changelog = (ROOT / "CHANGELOG.md").read_text()
        self.assertIn(f"## [{PLUGIN['version']}]", changelog)


class TestMcpServer(unittest.TestCase):
    TOOL_PREFIX = "mcp__plugin_metabolift_metabolift__"

    def test_remote_http_server_signs_in_by_itself(self):
        """The Claude apps register through DCR/CIMD, so there's no pre-registered oauth block."""
        servers = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]
        self.assertEqual(list(servers), ["metabolift"])
        server = servers["metabolift"]
        self.assertEqual(server["type"], "http")
        self.assertRegex(server["url"], r"^https://[^/]+/mcp$")
        self.assertNotIn("oauth", server)
        self.assertNotIn("headers", server)

    def test_skills_only_preapprove_read_tools(self):
        for skill in SKILLS:
            allowed = read_frontmatter(skill / "SKILL.md")["allowed-tools"].split()
            tools = [t[len(self.TOOL_PREFIX):] for t in allowed if t.startswith(self.TOOL_PREFIX)]
            with self.subTest(skill=skill.name):
                self.assertIn("get_profile", tools)
                self.assertTrue(all(t.startswith(("get_", "list_")) for t in tools), tools)
                self.assertFalse([t for t in allowed if t.startswith("mcp__") and not t.startswith(self.TOOL_PREFIX)])

    def test_every_skill_connects_first(self):
        for skill in SKILLS:
            text = (skill / "SKILL.md").read_text()
            with self.subTest(skill=skill.name):
                self.assertIn("references/shared/connect.md", text)
                self.assertIn("get_profile", text)


class TestSkills(unittest.TestCase):
    def test_expected_skills(self):
        self.assertEqual([p.name for p in SKILLS],
                         ["meal-planner", "onboarding", "progress-checkin", "strength-program"])

    def test_frontmatter(self):
        for skill in SKILLS:
            fm = read_frontmatter(skill / "SKILL.md")
            with self.subTest(skill=skill.name):
                self.assertEqual(fm.get("name"), skill.name)
                self.assertTrue(set(fm) <= PORTABLE_SKILL_KEYS, set(fm) - PORTABLE_SKILL_KEYS)
                desc = fm["description"]
                self.assertLess(len(desc), 600, "keep descriptions tight; they're always in context")
                self.assertNotRegex(desc, r"[<>]")
                self.assertRegex(desc, r"^[A-Z][a-z]+s ", "third person, e.g. 'Creates ...'")
                self.assertIn("Use when", desc)

    def test_skill_size(self):
        for skill in SKILLS:
            lines = (skill / "SKILL.md").read_text().count("\n")
            self.assertLess(lines, 120, f"{skill.name}/SKILL.md should stay lean; move detail to references/")

    def test_relative_links_resolve(self):
        for md in list((ROOT / "skills").rglob("*.md")) + [ROOT / "agents" / "coach.md"]:
            for target in re.findall(r"\]\(((?!https?:|#)[^)]+)\)", md.read_text()):
                with self.subTest(file=str(md.relative_to(ROOT)), link=target):
                    self.assertTrue((md.parent / target).exists())

    def test_links_stay_inside_the_skill(self):
        """In claude.ai chat only the skill's own folder exists, so nothing may point outside it."""
        for skill in SKILLS:
            for md in skill.rglob("*.md"):
                for target in re.findall(r"\]\(((?!https?:|#)[^)]+)\)", md.read_text()):
                    resolved = (md.parent / target).resolve()
                    with self.subTest(file=str(md.relative_to(ROOT)), link=target):
                        self.assertTrue(resolved.is_relative_to(skill.resolve()), resolved)

    def test_no_plugin_root_or_local_profile(self):
        """Skills run from their own folder and use the app profile only."""
        for path in [*(ROOT / "skills").rglob("*.md"), ROOT / "agents" / "coach.md"]:
            text = path.read_text()
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotIn("CLAUDE_PLUGIN_ROOT", text)
                self.assertNotRegex(text, r"~/\.metabolift|\.metabolift/|profile\.md|log\.md")

    def test_scripts_resolve_inside_each_skill(self):
        for skill in SKILLS:
            text = (skill / "SKILL.md").read_text()
            for name in set(re.findall(r"scripts/(\w+\.py)", text)):
                with self.subTest(skill=skill.name, script=name):
                    self.assertTrue((skill / "scripts" / name).is_file())

    def test_generated_copies_in_sync(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_skills", ROOT / "tools" / "build_skills.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        from helpers import run_cli
        code, _, err = run_cli(mod.main, ["--check"])
        self.assertEqual(code, 0, err)

    def test_scripts_are_stdlib_only(self):
        allowed_local = {p.stem for p in (ROOT / "scripts").glob("*.py")}
        import sys
        stdlib = set(getattr(sys, "stdlib_module_names", ())) or None
        for script in (ROOT / "scripts").glob("*.py"):
            for mod in re.findall(r"^\s*(?:from|import)\s+([a-zA-Z_]\w*)", script.read_text(), re.M):
                if mod in allowed_local or mod == "__future__":
                    continue
                if stdlib is not None:
                    self.assertIn(mod, stdlib, f"{script.name} imports non-stdlib module {mod}")


class TestAgent(unittest.TestCase):
    def test_coach(self):
        fm = read_frontmatter(ROOT / "agents" / "coach.md")
        self.assertIn("mcp__plugin_metabolift_metabolift__get_profile", fm["tools"])
        self.assertEqual(fm["name"], "coach")
        self.assertTrue(fm["description"])
        for key in ("permissionMode", "hooks", "mcpServers"):
            self.assertNotIn(key, fm, f"{key} is ignored in plugin agents")
        for skill in SKILLS:
            self.assertIn(f"metabolift:{skill.name}", fm["skills"])



class TestUploadZip(unittest.TestCase):
    def test_zip_holds_the_runtime_plugin_only(self):
        import importlib.util
        import tempfile
        import zipfile
        spec = importlib.util.spec_from_file_location("build_zip", ROOT / "tools" / "build_zip.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metabolift.zip"
            mod.build(out)
            names = zipfile.ZipFile(out).namelist()
        self.assertEqual([n for n in names if n.endswith("plugin.json")], [".claude-plugin/plugin.json"])
        self.assertIn(".mcp.json", names)
        self.assertIn("skills/meal-planner/scripts/macros.py", names)
        self.assertIn("skills/meal-planner/references/recipes.json", names)
        self.assertIn("skills/onboarding/references/shared/connect.md", names)
        for prefix in ("tests/", "evals/", "tools/", "shared/", "scripts/", "contract/", "docs/", ".github/"):
            self.assertFalse([n for n in names if n.startswith(prefix)], prefix)


if __name__ == "__main__":
    unittest.main()
