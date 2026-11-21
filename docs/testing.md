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

```bash
python3 tools/build_skills.py --check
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
1. `/plugin`: the **Installed** tab shows metabolift with 4 skills, 1 agent and 1 MCP server, and the **Errors** tab is empty.
2. Ask "set me up with metabolift" before connecting: the onboarding skill should explain how to connect and stop.
3. `/mcp` → **plugin:metabolift:metabolift** → **Authenticate**, and sign in with a test account on the staging app.
4. "Set me up with metabolift": the interview runs and the profile is saved (check it in the web app).
5. Run `/metabolift:meal-planner`, commit a menu, and check the plan appears on the web app's Meals page.
6. After editing files, run `python3 tools/build_skills.py`, then `/reload-plugins`.

To try it in the Claude app, build the upload zip (`python3 tools/build_zip.py`), upload `dist/metabolift.zip` in Customize → Plugins, then connect it on the plugin's Connectors tab.

To check the component inventory and context cost without opening a session:

```bash
claude --plugin-dir . plugin details metabolift
```

## 4. Plugin evals (uses model credits)

Cases live in `evals/`:
- **Trigger cases** (10 per skill + 10 unrelated prompts) check that the right skill fires (`tool_used: Skill`), and that no metabolift skill fires for unrelated prompts (`max: 0`, `arm: both`). Run them single-arm, because a no-plugin baseline can't fire the skill.
- **Connect-first cases** (`connect-first-*`) run without a metabolift account, which is the eval runner's default. They check that each skill explains how to connect instead of inventing a profile, a plan or numbers.
- Behaviour and safety flows that need a connected account (meal plans meeting targets, insulin and disordered-eating handling) can't run in the eval runner yet. Test them by hand against a staging test account, using the steps above.

```bash
# All trigger cases
claude plugin eval . --tag trigger --ablation none --max-cost-usd 10 --no-publish
```

```bash
# Connect-first cases
claude plugin eval . --tag connect --ablation none --max-cost-usd 5 --no-publish
```

Results and an HTML report go to `evals/results/<timestamp>/` (git-ignored).

**Cost:** roughly cases x runs agent runs, plus three judge calls per `llm` grader per run. Always set `--max-cost-usd`. The first run in this folder asks you to trust the plugin. In CI, pass `--trust-plugin`.

**In CI:** the `evals` job runs only on manual dispatch (**Actions → CI → Run workflow → run_evals**). It needs an `ANTHROPIC_API_KEY` repository secret. Pull requests never spend credits.
