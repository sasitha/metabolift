import json
import re
import unittest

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
        entries = {e["name"]: e for e in MARKET["plugins"]}
        self.assertEqual(set(entries), {"metabolift", "metabolift-cloud"})
        self.assertEqual(entries["metabolift"]["source"], "./")
        self.assertEqual(entries["metabolift-cloud"]["source"], "./cloud")
        for entry in entries.values():
            self.assertNotIn("version", entry, "version belongs in plugin.json only")

    def test_base_plugin_makes_no_network_calls(self):
        """The base plugin stays local; only the opt-in cloud plugin declares an MCP server."""
        self.assertFalse((ROOT / ".mcp.json").exists())
        self.assertNotIn("mcpServers", PLUGIN)


class TestCloudPlugin(unittest.TestCase):
    CLOUD = ROOT / "cloud"
    CALLBACK_PORT = 47821  # must match the backend's PLUGIN_CALLBACK_PORT (Cognito callback URL)
    TOOL_PREFIX = "mcp__plugin_metabolift-cloud_metabolift__"

    def test_manifest(self):
        manifest = json.loads((self.CLOUD / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(manifest["name"], "metabolift-cloud")
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        self.assertIn("privacyPolicyUrl", manifest)

    def test_mcp_server(self):
        servers = json.loads((self.CLOUD / ".mcp.json").read_text())["mcpServers"]
        self.assertEqual(list(servers), ["metabolift"])
        server = servers["metabolift"]
        self.assertEqual(server["type"], "http")
        self.assertRegex(server["url"], r"^https://[^/]+/mcp$")
        self.assertTrue(server["oauth"]["clientId"])
        self.assertEqual(server["oauth"]["callbackPort"], self.CALLBACK_PORT)
        # Cognito resource binding: the custom scopes live under a resource server named by the MCP URL.
        self.assertEqual(server["oauth"]["scopes"].split(),
                         ["openid", "email", f"{server['url']}/read", f"{server['url']}/write"])

    def test_skills_only_preapprove_read_tools(self):
        for skill in SKILLS:
            allowed = read_frontmatter(skill / "SKILL.md")["allowed-tools"].split()
            tools = [t[len(self.TOOL_PREFIX):] for t in allowed if t.startswith(self.TOOL_PREFIX)]
            with self.subTest(skill=skill.name):
                self.assertIn("get_profile", tools)
                self.assertTrue(all(t.startswith(("get_", "list_")) for t in tools), tools)
                self.assertIn("shared/cloud.md", (skill / "SKILL.md").read_text())

    def test_version_matches_changelog(self):
        changelog = (ROOT / "CHANGELOG.md").read_text()
        self.assertIn(f"## [{PLUGIN['version']}]", changelog)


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

    def test_plugin_root_references_exist(self):
        for md in list((ROOT / "skills").rglob("*.md")) + [ROOT / "agents" / "coach.md"]:
            for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+\.(?:md|py))", md.read_text()):
                with self.subTest(file=str(md.relative_to(ROOT)), ref=rel):
                    self.assertTrue((ROOT / rel).exists())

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
        self.assertEqual(fm["name"], "coach")
        self.assertTrue(fm["description"])
        for key in ("permissionMode", "hooks", "mcpServers"):
            self.assertNotIn(key, fm, f"{key} is ignored in plugin agents")
        for skill in SKILLS:
            self.assertIn(f"metabolift:{skill.name}", fm["skills"])


if __name__ == "__main__":
    unittest.main()
