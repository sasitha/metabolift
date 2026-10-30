---
name: meal-planner
description: Creates blood-sugar-aware, heart-healthy weekly meal plans, recipes and grocery lists matched to the user's metabolift profile (protein and calorie targets, diet, allergies, cuisines, batch-cook day). Use when the user asks for a meal plan, meal prep, what to eat this week, recipes, a grocery or shopping list, or help hitting protein, fibre or macro targets.
allowed-tools: Read Write(~/.metabolift/**) Edit(~/.metabolift/**) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*)
license: MIT
---

# Meal planner

Read first:
- `${CLAUDE_PLUGIN_ROOT}/shared/safety.md`: overrides everything.
- [references/nutrition-framework.md](references/nutrition-framework.md): the rules and the quality checklist.
- [references/recipe-library.md](references/recipe-library.md): recipes with macros. Prefer these; their ids work with `macros.py`.

## 1. Profile and targets
- Print the disclaimer from `safety.md` if it hasn't been shown this session.
- Read `./.metabolift/profile.md`, else `~/.metabolift/profile.md`.
- **No profile:** offer `/metabolift:onboarding`. If the user wants a plan now, ask only for diet pattern, allergies/exclusions, goal, and age/height/weight (or a calorie target they already use). Then continue.
- Targets: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/targets.py" --profile --json`.
  - Exit 3, or `nutrition_mode: general`: use **general mode** (framework §8). No numbers anywhere in the output.
  - Script unavailable: use `${CLAUDE_PLUGIN_ROOT}/shared/formulas.md` and label the targets estimates.

## 2. Clarify only if needed
Defaults: 7 days, full plan, profile exclusions. Ask one short question only if the request leaves something open that changes the output: number of days, exclusions this week, or full plan vs recipes only vs grocery list only. Otherwise go straight to the plan.

## 3. Build the plan
- Choose recipes with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/macros.py" list --diet <pattern> --exclude <allergens>`. Add `--meal` / `--cuisine` / `--batch` as needed.
- Favour the profile's cuisines. Repeat batch recipes on purpose rather than inventing 21 dishes.
- You may add recipes that aren't in the library. Give them per-serving macro estimates and mark them "(est.)".
- Apply every rule in the framework: protein spread, low-GI carbs, fats, vegetables, eating window, shake, batch day.
- Write the plan as JSON (format in `macros.py --help`) to `~/.metabolift/plans/<YYYY-MM-DD>.json`. Then run:
  - `macros.py audit <plan> --profile`: the daily macro audit table, with flags
  - `macros.py grocery <plan>`: quantities scaled to servings
- If a day is flagged, adjust portions or swap items and re-run until it's clean, or explain why a flag stays (e.g. a rest day is slightly lower in calories).
- **No Python / no writes:** sum the macros yourself from the library values and say the totals are hand-calculated.

## 4. Output (skip sections the user didn't ask for; no preamble)
1. **Weekly overview** table: Day | Breakfast | Lunch | Dinner | Snacks/Shake. Mark batch items **(B)** and leftovers **(L)**.
2. **Daily macro audit** table from `macros.py audit` (protein, carbs, fat, fibre, kcal, flags, weekly avg). Omit in general mode.
3. **Day detail** (only if asked): times inside the eating window if one is set, post-meal walk prompts.
4. **Batch-cook plan** (if `batch_day` is set): what to cook, in what order, and which days each item covers.
5. **Recipe cards** for each unique recipe used, in the card format in the framework (§7).
6. **Grocery list** grouped by store section, from `macros.py grocery`, with region-neutral names. Add local brand suggestions only if the profile has `country`.

Before replying, run the framework's quality checklist (§10) and fix anything that fails.
