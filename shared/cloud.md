# Syncing with the metabolift app (optional)

This applies only when the `metabolift-cloud` plugin is installed and tools named `mcp__plugin_metabolift-cloud_metabolift__*` are available. Without them, use the local files as usual and don't mention the app.

When the tools are available, **the app is the source of truth** for the profile, meal plans, pantry and weigh-ins. Local files are a fallback.

## Profile
- Call `get_profile` before anything else. Map it to local field names with the table in `${CLAUDE_PLUGIN_ROOT}/contract/README.md`: `goal` muscle→lean_bulk and lose→cut; `experience` new/mid/adv → beginner/intermediate/advanced; `sex` m/f/x → male/female/empty.
- **`numbersWithheld: true` overrides everything.** Show no calories, macros, portion weights or body weight, and don't ask for them. The server already leaves them out.
- To run `targets.py` on it, write the converted profile to `~/.metabolift/profile.md`, and tell the user that's a local copy of their app profile.
- Profile changes the user asks for go to `update_profile` (camelCase). Send only the changed fields. That includes the health screen: `safetyFlags`, `nutritionMode`.
- **"Profile not found"** means they haven't finished setup in the app. Onboard them locally as usual, then suggest finishing setup in the app so the two can sync. The plugin can't create the app profile.

## Meal planner
- **While drafting**, call `get_pantry` and favour what's in stock. Note anything low or out. Drafts are not saved to the app.
- **After the user commits**, run the audit and grocery list locally as usual. Then:
  1. For each item, get the macros for its servings from `macros.py show <id>` (scale by servings).
  2. Call `save_meal_plan` with `startDate`, `endDate` and `days`. Each day has `slots` (breakfast, lunch, snack, dinner), each slot has `items`, and each item is `{recipeId, name, macros: {kcal, proteinG, carbsG, fatG}}`. In number-free mode, still send macros: the app needs them, and the user won't see them.
  3. Tell the user the plan is in the app.
- **Changing a saved plan:** read it with `get_meal_plan`, then call `update_plan_days` with each day's `expectedVersion`.
- **On a version conflict,** the app changed first. Re-read the plan, show the user what changed, and ask before writing again. Never overwrite blindly.
- **Groceries:** keep `macros.py grocery` for plugin recipes. `build_grocery_list` only covers recipes the app's catalog knows. Offer it when the plan uses app recipes.

## Strength program and check-ins
- `get_progress` returns weigh-ins (unless numbers are withheld) and all-time training bests. Use the bests for stall detection alongside `log.md`.
- A weigh-in from a check-in also goes to `log_weight`. Waist, sleep, stress, energy and lab values stay in the local `log.md`; the app has no field for them yet.

## Errors and privacy
- **Server unreachable or not signed in:** say so in one line (sign in via `/mcp`), carry on with the local files, and don't retry in a loop.
- **A missing-permission error:** ask the user to reconnect in `/mcp`.
- Only write what the user asked for or approved. Don't copy local notes or lab values to the app unasked.
