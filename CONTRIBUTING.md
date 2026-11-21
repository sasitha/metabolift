# Contributing

Thanks for helping. metabolift gives health-adjacent guidance, so correctness and safety come before features.

## Setup

```bash
git clone https://github.com/<GITHUB_USER>/metabolift && cd metabolift
python3 -m unittest discover -s tests -v   # Python 3.10+, no dependencies
claude --plugin-dir .                       # load the plugin from source; /reload-plugins after edits
claude plugin validate --strict .
```

## Commits and versions

- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat(meal-planner): ...`, `fix(scripts): ...`, `docs: ...`, `test(evals): ...`.
- Update `CHANGELOG.md` under **Unreleased**.
- Maintainers bump `version` in `.claude-plugin/plugin.json` (only there) on release, and tag it with `claude plugin tag --push`.

## What goes where

| Change | Location |
|---|---|
| Arithmetic (targets, sums, trends) | `scripts/`, with tests in `tests/`. Standard library only. Then run `python3 tools/build_skills.py`. |
| Rules the model follows | the skill's `references/`, or `shared/` when several skills use it (then run `python3 tools/build_skills.py`). Keep `SKILL.md` lean (under about 80 lines). Skills may only link to files inside their own folder. |
| Recipes | `skills/meal-planner/references/recipes.json`, then run `python3 scripts/render_recipes.py` |
| Trigger prompts | `tools/trigger_prompts.json`, then run `python3 tools/gen_trigger_evals.py` |
| Behaviour or safety eval | a new folder in `evals/` with `prompt.md` and `graders/` |

### Adding a recipe
- Per-serving macros must satisfy `kcal ≈ 4P + 4C + 9F - 2 x fibre` (within 3%). The tests check this.
- Each recipe needs these tags: `cuisine`, `meal`, `diet` (the most restrictive diet it fits), `allergens`, `batch`, `gi`.
- Main meals need ≥ 18 g protein. Saturated fat must be modest. Prefer low-GI carbs.
- Use authentic ingredients for the cuisine and region-neutral names. No brand names in the data.

## Safety review (required)

PRs that touch `shared/safety.md`, a skill's safety handling, or the guards in `targets.py` / `checkin.py` need:
1. A short rationale with a citation from a recognised guideline (WHO, ADA, AHA, ISSN, ACSM, KDIGO, or national equivalents).
2. Tests for the guard, and an eval case if the behaviour is model-driven.
3. No diagnosing, no medication advice, no invented statistics.

## Privacy

Never commit personal data: no real profiles, logs, names or account details. Example profiles in docs and tests must be fictional. Don't commit test-account credentials.
