---
name: meal-planner
description: Creates blood-sugar-aware, heart-healthy weekly meal plans, recipes and grocery lists matched to the user's metabolift profile (protein and calorie targets, diet, allergies, cuisines, batch-cook day), drafts them with the user, and saves the committed plan to their metabolift app. Use when the user asks for a meal plan, meal prep, what to eat this week, recipes, a grocery or shopping list, help hitting protein, fibre or macro targets, or wants to add recipes to their meal library.
allowed-tools: Read Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*) Write(/tmp/metabolift/**) mcp__plugin_metabolift_metabolift__get_profile mcp__plugin_metabolift_metabolift__get_pantry mcp__plugin_metabolift_metabolift__list_recipes mcp__plugin_metabolift_metabolift__get_current_meal_plan mcp__plugin_metabolift_metabolift__list_meal_plans mcp__plugin_metabolift_metabolift__get_meal_plan mcp__plugin_metabolift_metabolift__get_days mcp__plugin_metabolift_metabolift__get_grocery_list mcp__plugin_metabolift_metabolift__list_ingredients mcp__plugin_metabolift_metabolift__get_recipe mcp__plugin_metabolift_metabolift__get_circle
license: MIT
---

# Meal planner

**Scripts** live in this skill's `scripts/` folder. In Claude Code and Cowork run them as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" ...`; in claude.ai chat run `python3 scripts/<name>.py ...` from this skill's folder. Scratch files go in `/tmp/metabolift/`.

## 0. Connect and load the profile
- Follow [references/shared/connect.md](references/shared/connect.md): call `get_profile`. Not connected → explain how to connect and stop.
- Read [references/shared/safety.md](references/shared/safety.md): it overrides everything. Print its disclaimer once per conversation.
- Also read [references/nutrition-framework.md](references/nutrition-framework.md) (the rules and the quality checklist) and [references/recipe-library.md](references/recipe-library.md) (recipes with macros; prefer these, their ids work with `macros.py`).
- Call `get_circle`: meal plans, groceries, the pantry and recipes are shared with everyone in the user's circle (their household). With more than one member, plan for all of them (see **Household** below).
- Save the `get_profile` result to `/tmp/metabolift/profile.json`, then run `scripts/targets.py --app-profile /tmp/metabolift/profile.json --json`.
  - Exit 3, or `numbersWithheld: true`: use **general mode** (framework §8). No numbers anywhere in the output.
  - If the fresh targets differ from the saved `targets`, plan to the fresh ones and say so in one line.
  - Script unavailable: use [references/shared/formulas.md](references/shared/formulas.md) and label the targets estimates.

## Household (a circle with more than one member)
- **One menu for everyone.** Respect the circle's combined `allergies` and `exclusions`, and its strictest `dietaryPattern`. Lean towards cuisines most members share. A member who needs something different for one meal gets a simple swap noted for them, not a second menu.
- **Portions.** Each member eats their usual `portion` of a shared meal; cook `servingsPerMeal` serves per meal. The grocery list already counts everyone, so don't multiply quantities yourself. Macro audits and targets are the user's own: audit for them at their portion.
- **Care needs.** If any member has `steadyCarbs`, keep that meal's carbs steady from day to day and never suggest skipping or fasting. Show no calories, macros or grams about members in `numbersWithheldFor`; describe their portion in words.
- **Privacy.** Don't ask for or mention other members' weights or health details; `get_circle` gives everything the menu needs.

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
- **Commit** when the user approves ("looks good", "lock it in", "go ahead"), or when the first request asks for the finished plan without a review ("full plan, no back-and-forth", "just pick for me"). A request for only recipes or only a grocery list uses the plan they mean (`get_current_meal_plan`, or `list_meal_plans` then `get_meal_plan`; on a Sunday they usually mean next week's). A grocery list can cover several plans: if they want more than one week, ask which. If there isn't a plan, draft first.

## 3. Finalise the committed menu
- Write it as JSON (format in `macros.py --help`) to `/tmp/metabolift/plan.json`. Then run:
  - `scripts/macros.py audit /tmp/metabolift/plan.json --app-profile /tmp/metabolift/profile.json`: the daily macro audit table, with flags
- If a day is flagged, fix it with portions, sides, snacks or the shake and re-run until it's clean, or explain why a flag stays (e.g. a rest day is slightly lower in calories). Don't change a committed dish without asking: propose the swap and wait.
- **Save to the app** with `save_meal_plan`:
  - `startDate`, `endDate`, `name`.
  - `days`: each has `date`, `dayType` (`training` or `rest`), and `slots` (`breakfast`, `lunch`, `snack`, `dinner`). Each slot has `items`; each item is `{recipeId, name, macros: {kcal, proteinG, carbsG, fatG}}`.
  - Get each item's macros for its servings from `scripts/macros.py show <id> --servings <n>`. "(est.)" dishes use your estimates, with a slug for `recipeId`.
  - Send macros in general mode too: the app needs them, and the user won't see them.
- **Changes after saving:** `get_meal_plan`, then `update_plan_days` with each day's `expectedVersion`. Re-run the audit and rebuild the grocery list. On a version conflict, re-read, show what changed in the app, and ask.
- **Groceries: the app builds the list, never you.** It adds up every recipe, takes off what's in the pantry and rounds to packs, so the list matches the app. It can only count recipes it has, so:
  1. **Hand over the recipes.** Send every recipe in the plan to `save_recipes` under the plan's own `recipeId`s, up to 25 per call. The app refuses catalog recipes by name: drop those and resend the rest.
     - Library recipes: the `ingredients` and `serves` from [references/recipes.json](references/recipes.json), and macros per serve from `macros.py show <id>`.
     - "(est.)" dishes, including ones that aren't in the library: write out a realistic ingredient list for the whole recipe, with your macro estimates per serve.
     - Map every ingredient to an id from `list_ingredients` where one fits, in that ingredient's unit (`g`, `ml`, `each` or `can`; convert "1 bunch", "2 cloves" and the like). Make up a slug only for an ingredient the catalog doesn't have. Quantities are for the whole recipe, and `portions` is how many serves it makes.
  2. **Build:** `build_grocery_list` with the plan's `planId`, and `planIds` when the list covers several weeks.
  3. **Show** the result: `items` to buy grouped by `aisle`, `covered` (already in the pantry: "you have enough"), and `pantry` (staples to check). If pantry tracking is off, `covered` is empty; say that stock wasn't taken off and the user can turn pantry tracking on in the app.
  - Recipes saved this way appear among the user's own recipes in the app.
  - Use `macros.py grocery /tmp/metabolift/plan.json` only when the app can't be reached, and say the list isn't in the app.
- **No code execution:** sum the macros yourself from the library values and say the totals are hand-calculated.

Output (skip sections the user didn't ask for; no preamble):
1. **Final weekly overview** table, and a line saying it's saved to their metabolift app.
2. **Daily macro audit** table from `macros.py audit` (protein, carbs, fat, fibre, kcal, flags, weekly avg). Omit in general mode.
3. **Day detail** (only if asked): times inside the eating window if one is set, post-meal walk prompts.
4. **Batch-cook plan** (if `batchDay` is set): what to cook, in what order, and which days each item covers.
5. **Recipe cards** for each unique recipe used, in the card format in the framework (§7).
6. **Grocery list** from `build_grocery_list`, grouped by aisle, with what the pantry covers. Add local brand suggestions only if the profile has `country`.

Before the final reply, run the framework's quality checklist (§10) and fix anything that fails.

## Add recipes to the meal library (no plan needed)
When the user wants to keep recipes ("save this to my recipes", "add some high-protein breakfasts to my library"), or likes a dish you suggested:
1. Check what's there: `list_recipes` (source `mine`, and `catalog` with a `q`), so you don't add a duplicate. Open one with `get_recipe` to see its ingredients and steps.
2. Draft each new recipe for the user as a recipe card (framework §7): name, serves, ingredients for the whole recipe, numbered steps, macros per serve (left out in general mode). Fit it to the profile's diet, allergies and cuisines.
3. When they agree, call `save_recipes` with up to 25 recipes: `recipeId` a slug from the name, `name`, `portions`, `macros` per portion, `ingredients` mapped to `list_ingredients` ids in their units (as in step 3 above), `steps` (up to 30, one action each), and `tags`, `dietTags`, `allergens`, `prepMinutes` where they apply. Saving the same `recipeId` again replaces it, so check before reusing one.
4. Say they're in the app's recipe library, where the steps show when cooking, and that meal plans can use them by `recipeId`.
