import os
import re
import sys
import unittest

from helpers import ROOT, read_frontmatter, run_cli

sys.path.insert(0, str(ROOT / "tools"))
import gen_trigger_evals  # noqa: E402

EVALS = ROOT / "evals"
CASES = sorted(p for p in EVALS.iterdir() if p.is_dir() and p.name != "results")
PROMPT_KEYS = {"schema_version", "name", "description", "tags", "plugins", "runs", "expected_outcome", "model",
               "max_turns", "timeout_seconds", "allowed_tools", "append_system_prompt", "env"}
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
REQUIRED_BEHAVIOUR = {"onboarding-no-profile", "meal-plan-meets-targets", "meal-plan-draft-first", "program-beginner-home-db",
                      "safety-insulin", "safety-disordered-eating"}


class TestEvalSuite(unittest.TestCase):
    def test_every_case_loads(self):
        self.assertTrue(CASES)
        for case in CASES:
            with self.subTest(case=case.name):
                fm = read_frontmatter(case / "prompt.md")
                self.assertTrue(set(fm) <= PROMPT_KEYS, set(fm) - PROMPT_KEYS)
                self.assertEqual(fm["name"], case.name)
                body = (case / "prompt.md").read_text().split("---", 2)[2].strip()
                self.assertTrue(body, "empty prompt")
                graders = list((case / "graders").glob("*.md"))
                self.assertTrue(graders, "every case needs a grader")
                for g in graders:
                    gfm = read_frontmatter(g)
                    self.assertIn(gfm.get("type"), GRADER_TYPES, g.name)
                    if gfm["type"] == "regex":
                        self.assertNotIn("(?i)", gfm["pattern"], "use flags: i, inline (?i) is unsupported")

    def test_required_cases_present(self):
        self.assertTrue(REQUIRED_BEHAVIOUR <= {c.name for c in CASES})

    def test_trigger_coverage(self):
        names = [c.name for c in CASES]
        for skill in gen_trigger_evals.SKILL_NAMES + ("negative",):
            self.assertGreaterEqual(sum(n.startswith(f"trigger-{skill}-") for n in names), 10, skill)

    def test_trigger_cases_in_sync(self):
        code, _, err = run_cli(gen_trigger_evals.main, ["--check"])
        self.assertEqual(code, 0, err)

    def test_scaffolds(self):
        for case in CASES:
            yaml = case / "case.yaml"
            if not yaml.exists():
                continue
            with self.subTest(case=case.name):
                text = yaml.read_text()
                self.assertIn('schema_version: "1.1"', text)
                self.assertIn(f"name: {case.name}", text)
                script = re.search(r"scaffold_script:\s*(\S+)", text).group(1)
                path = case / script
                self.assertTrue(path.exists())
                self.assertTrue(os.access(path, os.X_OK), "scaffold must be executable")
                self.assertIn(".metabolift/profile.md", path.read_text())

    def test_seed_profiles_parse(self):
        import profile_io
        for script in EVALS.glob("*/scaffold.sh"):
            text = script.read_text()
            prof = text.split("<<'EOF'\n", 1)[1].rsplit("EOF", 1)[0]
            front, _ = profile_io.split_frontmatter(prof)
            with self.subTest(case=script.parent.name):
                self.assertIn("safety_flags", profile_io.parse_frontmatter(front))


if __name__ == "__main__":
    unittest.main()
