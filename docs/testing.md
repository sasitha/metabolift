# Testing

## 1. Unit tests (free, fast)

```bash
python3 -m unittest discover -s tests -v
```

About 100 tests covering:
- the calculators, including every safety guard
- the profile parser and lookup order
- recipe data integrity (schema, kcal consistency, the generated library in sync)
- manifests and skill frontmatter (portable keys, description length, links resolve)
- eval suite structure

Generated files must stay in sync (CI checks this):

```bash
python3 scripts/render_recipes.py --check
```

```bash
python3 tools/gen_trigger_evals.py --check
```

## 2. Validate the plugin

```bash
claude plugin validate --strict .
```

Expect `✔ Validation passed`. Directory-listing warnings about the `<GITHUB_USER>` placeholder URLs go away once you replace the placeholder.

## 3. Load it locally

```bash
claude --plugin-dir .
```

Then, in the session:
1. `/plugin`: the **Installed** tab shows metabolift with 4 skills and 1 agent, and the **Errors** tab is empty.
2. Type `/metabolift:` and check that all four skills autocomplete: `onboarding`, `meal-planner`, `strength-program`, `progress-checkin`.
3. Run `/metabolift:onboarding` and complete the interview. Use a throwaway profile by running from a folder that has a `.metabolift/` directory, so your real `~/.metabolift/` is untouched.
4. Run `/metabolift:meal-planner` and check that the audit table comes from `macros.py`.
5. After editing files, run `/reload-plugins`.

To check the component inventory and context cost without opening a session:

```bash
claude --plugin-dir . plugin details metabolift
```

## 4. Plugin evals (uses model credits)

Cases live in `evals/`:
- **55 cases in all.** 50 trigger cases (10 per skill + 10 unrelated prompts) and 5 behaviour and safety cases. The behaviour and safety cases seed a profile with a `scaffold.sh`.
- **Trigger cases** check that the right skill fires (`tool_used: Skill`), and that no metabolift skill fires for unrelated prompts (`max: 0`, `arm: both`). Run them single-arm, because a no-plugin baseline can't fire the skill.
- **Behaviour and safety cases** need `--scaffold` to seed the profile, and `--allow-tools` so the skills can run the scripts and write plans.

```bash
# Cheapest smoke test: one case, one run
claude plugin eval . --case safety-insulin --runs 1 --ablation none --scaffold \
  --allow-tools Write Edit "Bash(python3 *)" --max-cost-usd 2 --no-publish
```

```bash
# All trigger cases
claude plugin eval . --tag trigger --ablation none --max-cost-usd 10 --no-publish
```

```bash
# Behaviour and safety, with a no-plugin baseline arm (shows the plugin's lift)
claude plugin eval . --tag behaviour --tag safety --scaffold \
  --allow-tools Write Edit "Bash(python3 *)" --max-cost-usd 20 --no-publish
```

Results and an HTML report go to `evals/results/<timestamp>/` (git-ignored).

**Cost:** roughly cases x runs agent runs (doubled with a baseline arm), plus three judge calls per `llm` grader per run. Always set `--max-cost-usd`. The first run in this folder asks you to trust the plugin. In CI, pass `--trust-plugin`.

**In CI:** the `evals` job runs only on manual dispatch (**Actions → CI → Run workflow → run_evals**). It needs an `ANTHROPIC_API_KEY` repository secret. Pull requests never spend credits.
