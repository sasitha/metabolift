---
name: meal-planner
description: Creates blood-sugar-aware, heart-healthy weekly meal plans, recipes and grocery lists matched to the user's metabolift profile (protein and calorie targets, diet, allergies, cuisines, batch-cook day), drafts them with the user, and saves the committed plan to their metabolift app. Use when the user asks for a meal plan, meal prep, what to eat this week, recipes, a grocery or shopping list, or help hitting protein, fibre or macro targets.
allowed-tools: Read Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*) Write(/tmp/metabolift/**) mcp__plugin_metabolift_metabolift__get_profile mcp__plugin_metabolift_metabolift__get_pantry mcp__plugin_metabolift_metabolift__list_recipes mcp__plugin_metabolift_metabolift__get_current_meal_plan mcp__plugin_metabolift_metabolift__list_meal_plans mcp__plugin_metabolift_metabolift__get_meal_plan mcp__plugin_metabolift_metabolift__get_days mcp__plugin_metabolift_metabolift__get_grocery_list
license: MIT
---

# Meal planner

**Scripts** live in this skill's `scripts/` folder. In Claude Code and Cowork run them as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" ...`; in claude.ai chat run `python3 scripts/<name>.py ...` from this skill's folder. Scratch files go in `/tmp/metabolift/`.

## 0. Connect and load the profile
- Follow [references/shared/connect.md](references/shared/connect.md): call `get_profile`. Not connected → explain how to connect and stop.
- Read [references/shared/safety.md](references/shared/safety.md): it overrides everything. Print its disclaimer once per conversation.
- Also read [references/nutrition-framework.md](references/nutrition-framework.md) (the rules and the quality checklist) and [references/recipe-library.md](references/recipe-library.md) (recipes with macros; prefer these, their ids work with `macros.py`).
- Save the `get_profile` result to `/tmp/metabolift/profile.json`, then run `scripts/targets.py --app-profile /tmp/metabolift/profile.json --json`.
  - Exit 3, or `numbersWithheld: true`: use **general mode** (framework §8). No numbers anywhere in the output.
  - If the fresh targets differ from the saved `targets`, plan to the fresh ones and say so in one line.
  - Script unavailable: use [references/shared/formulas.md](references/shared/formulas.md) and label the targets estimates.

## 1. Clarify only if needed
Defaults: 7 days starting next Monday, profile exclusions. Check `list_meal_plans` for that week: plans can't overlap, so pick the next free week or ask whether to replace the existing plan. Ask one short question only if the request leaves something open that changes the menu.

## 2. Draft the menu (iterate until the user commits)
Menus usually take a few rounds (what's in stock, what they fancy). Until the user commits, show only the menu: **no macro audit, portion tuning, recipe cards or grocery list**, and nothing is saved.
- Call `get_pantry` and favour what's in stock; mention anything low or out that the menu needs.
- Choose recipes with `scripts/macros.py list --diet <pattern> --exclude <allergens>`. Add `--meal` / `--cuisine` / `--batch` as needed. The user's own app recipes (`list_recipes`) are fine too.
- Favour the profile's `cuisines`. Repeat batch recipes on purpose rather than inventing 21 dishes. Dishes outside the library are fine; mark them "(est.)".
- Design by the framework's rules (protein at every meal, low-GI carbs, fats, vegetables, legumes, oily fish, eating window, batch day), but don't total numbers yet.
- Reply with the **weekly overview** table (Day | Breakfast | Lunch | Dinner | Snacks/Shake; batch items **(B)**, leftovers **(L)**), one line per new dish on why it fits, then ask what to swap and to say when the menu is final.
- On changes: apply them, offer an alternative for anything unavailable, and show the updated overview. Repeat.
- **Commit** when the user approves ("looks good", "lock it in", "go ahead"), or when the first request asks for the finished plan without a review ("full plan, no back-and-forth", "just pick for me"). A request for only recipes or only a grocery list uses their current plan (`get_current_meal_plan`, or `get_meal_plan`). If there isn't one, draft first.

## 3. Finalise the committed menu
- Write it as JSON (format in `macros.py --help`) to `/tmp/metabolift/plan.json`. Then run:
  - `scripts/macros.py audit /tmp/metabolift/plan.json --app-profile /tmp/metabolift/profile.json`: the daily macro audit table, with flags
  - `scripts/macros.py grocery /tmp/metabolift/plan.json`: quantities scaled to servings
- If a day is flagged, fix it with portions, sides, snacks or the shake and re-run until it's clean, or explain why a flag stays (e.g. a rest day is slightly lower in calories). Don't change a committed dish without asking: propose the swap and wait.
- **Save to the app** with `save_meal_plan`:
  - `startDate`, `endDate`, `name`.
  - `days`: each has `date`, `dayType` (`training` or `rest`), and `slots` (`breakfast`, `lunch`, `snack`, `dinner`). Each slot has `items`; each item is `{recipeId, name, macros: {kcal, proteinG, carbsG, fatG}}`.
  - Get each item's macros for its servings from `scripts/macros.py show <id> --servings <n>`. "(est.)" dishes use your estimates, with a slug for `recipeId`.
  - Send macros in general mode too: the app needs them, and the user won't see them.
- **Changes after saving:** `get_meal_plan`, then `update_plan_days` with each day's `expectedVersion`. Re-run the audit and grocery list. On a version conflict, re-read, show what changed in the app, and ask.
- **Groceries:** the list comes from `macros.py grocery`. `build_grocery_list` only knows the app's own recipes; offer it when the plan uses them.
- **No code execution:** sum the macros yourself from the library values and say the totals are hand-calculated.

Output (skip sections the user didn't ask for; no preamble):
1. **Final weekly overview** table, and a line saying it's saved to their metabolift app.
2. **Daily macro audit** table from `macros.py audit` (protein, carbs, fat, fibre, kcal, flags, weekly avg). Omit in general mode.
3. **Day detail** (only if asked): times inside the eating window if one is set, post-meal walk prompts.
4. **Batch-cook plan** (if `batchDay` is set): what to cook, in what order, and which days each item covers.
5. **Recipe cards** for each unique recipe used, in the card format in the framework (§7).
6. **Grocery list** grouped by store section, from `macros.py grocery`, with region-neutral names. Add local brand suggestions only if the profile has `country`.

Before the final reply, run the framework's quality checklist (§10) and fix anything that fails.
