---
name: meal-planner
description: Creates blood-sugar-aware, heart-healthy weekly meal plans, recipes and grocery lists matched to the user's metabolift profile (protein and calorie targets, diet, allergies, cuisines, batch-cook day). Use when the user asks for a meal plan, meal prep, what to eat this week, recipes, a grocery or shopping list, or help hitting protein, fibre or macro targets.
allowed-tools: Read Write(~/.metabolift/**) Edit(~/.metabolift/**) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*) mcp__plugin_metabolift-cloud_metabolift__get_profile mcp__plugin_metabolift-cloud_metabolift__get_pantry mcp__plugin_metabolift-cloud_metabolift__list_recipes mcp__plugin_metabolift-cloud_metabolift__get_current_meal_plan mcp__plugin_metabolift-cloud_metabolift__list_meal_plans mcp__plugin_metabolift-cloud_metabolift__get_meal_plan mcp__plugin_metabolift-cloud_metabolift__get_days mcp__plugin_metabolift-cloud_metabolift__get_grocery_list
license: MIT
---

# Meal planner

Read first:
- `${CLAUDE_PLUGIN_ROOT}/shared/safety.md`: overrides everything.
- `${CLAUDE_PLUGIN_ROOT}/shared/cloud.md`: only if the metabolift app tools are available (the app is then the source of truth).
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
Defaults: 7 days, profile exclusions. Ask one short question only if the request leaves something open that changes the menu, e.g. number of days or exclusions this week. Otherwise go straight to the draft.

## 3. Draft the menu (iterate until the user commits)
Menus usually take a few rounds (what's in stock, what they fancy). Until the user commits, show only the menu: **no macro audit, portion tuning, recipe cards or grocery list.**
- Choose recipes with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/macros.py" list --diet <pattern> --exclude <allergens>`. Add `--meal` / `--cuisine` / `--batch` as needed.
- Favour the profile's cuisines. Repeat batch recipes on purpose rather than inventing 21 dishes. Dishes outside the library are fine; mark them "(est.)".
- Design by the framework's rules (protein at every meal, low-GI carbs, fats, vegetables, legumes, oily fish, eating window, batch day), but don't total numbers yet.
- Reply with the **weekly overview** table (Day | Breakfast | Lunch | Dinner | Snacks/Shake; batch items **(B)**, leftovers **(L)**), one line per new dish on why it fits, then ask what to swap and to say when the menu is final.
- On changes: apply them, offer an alternative for anything unavailable, and show the updated overview. Repeat.
- **Commit** when the user approves ("looks good", "lock it in", "go ahead"), or when the first request asks for the finished plan without a review ("full plan, no back-and-forth", "just pick for me"). A request for only recipes or only a grocery list uses the last committed plan in `~/.metabolift/plans/`. If there isn't one, draft first.

## 4. Finalise the committed menu
- Write it as JSON (format in `macros.py --help`) to `~/.metabolift/plans/<YYYY-MM-DD>.json`. Then run:
  - `macros.py audit <plan> --profile`: the daily macro audit table, with flags
  - `macros.py grocery <plan>`: quantities scaled to servings
- If a day is flagged, fix it with portions, sides, snacks or the shake and re-run until it's clean, or explain why a flag stays (e.g. a rest day is slightly lower in calories). Don't change a committed dish without asking: propose the swap and wait.
- Changes after commit: update the plan file and re-run audit and grocery.
- **No Python / no writes:** sum the macros yourself from the library values and say the totals are hand-calculated.

Output (skip sections the user didn't ask for; no preamble):
1. **Final weekly overview** table.
2. **Daily macro audit** table from `macros.py audit` (protein, carbs, fat, fibre, kcal, flags, weekly avg). Omit in general mode.
3. **Day detail** (only if asked): times inside the eating window if one is set, post-meal walk prompts.
4. **Batch-cook plan** (if `batch_day` is set): what to cook, in what order, and which days each item covers.
5. **Recipe cards** for each unique recipe used, in the card format in the framework (§7).
6. **Grocery list** grouped by store section, from `macros.py grocery`, with region-neutral names. Add local brand suggestions only if the profile has `country`.

Before the final reply, run the framework's quality checklist (§10) and fix anything that fails.
