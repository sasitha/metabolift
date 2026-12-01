# Architecture

## Components

| Layer | Files | Role |
|---|---|---|
| Manifests | `.claude-plugin/plugin.json`, `marketplace.json` | The repo is both the plugin (`source: "./"`) and its own marketplace, named `metabolift`. |
| MCP server | `.mcp.json` | One remote (`http`) server, `metabolift`, in the metabolift backend. Claude Code loads it directly; the Claude app shows it on the plugin's Connectors tab. Sign-in is OAuth (dynamic client registration or client ID metadata documents), so the file has no client ID. |
| Skills | `skills/<name>/SKILL.md` + `references/` + `scripts/` | Lean workflow instructions. Each skill folder is self-contained, because claude.ai chat runs a skill from its own folder only. Invoked as `/metabolift:<name>` or from their descriptions. |
| Agent | `agents/coach.md` | Optional router for multi-step requests (Claude Code and Cowork; chat ignores agents). Preloads the four skills and orders them (check-in, then training, then food). |
| Shared rules | `shared/connect.md`, `safety.md`, `profile-schema.md`, `formulas.md`, `sources.md` | Single source, copied into each skill's `references/shared/` by `tools/build_skills.py`. |
| Scripts | `scripts/*.py` | Deterministic calculators, standard library only, each with a CLI and tests. Copied into the skills that use them. |
| Data | `skills/meal-planner/references/recipes.json` | Recipe source of truth. `recipe-library.md` is generated from it. |
| Contract | `contract/profile.schema.json`, `profile-cases.json` | The app profile's fields and the safety rules shared with the backend, which keeps a tested copy. |

There is no local user state. The profile, meal plans, workout program, weigh-ins and check-ins live in the user's metabolift account. Scripts get app data as JSON scratch files in `/tmp/metabolift/`.

## Data flow

0. **Every skill** follows `connect.md`: call `get_profile`. Not connected → explain how to connect and stop. Profile not found → onboarding.
1. **Onboarding** interviews the user (with the health screen), runs `targets.py --app-profile`, and saves the profile with `save_profile` (or changes it with `update_profile`).
2. **Meal planner** reads the profile, the circle (`get_circle`: the household the plan, groceries and pantry are shared with), pantry (`get_pantry`) and existing plans, chooses recipes with `macros.py list`, and shows a draft menu the user refines. Once the user commits, it runs `macros.py audit` (until no day is flagged) and saves the plan with `save_meal_plan`. For the grocery list it hands the plan's recipes to the app with `save_recipes` (ingredients mapped to `list_ingredients` ids), then `build_grocery_list` adds them up across the chosen plans and takes off the pantry; `macros.py grocery` is only the offline fallback. Later edits use `update_plan_days` with version checks. Outside a plan, it adds recipes the user wants to keep to their meal library with `save_recipes` (`get_recipe` reads one back).
3. **Strength program** reads the profile, `get_program`, `list_exercises` and `get_progress`, builds from `programming.md`, `exercise-library.md` and `cardio-and-desk.md`, and saves the agreed program with `save_program`. Exercises the app lacks go into the user's workout library with `save_exercises` first.
4. **Progress check-in** logs with `log_weight` and `log_checkin`, reads `get_progress`, runs `checkin.py trends`, and applies `adjustment-rules.md`.

The MCP server's own instructions also tell the model to call `get_profile` first in health, food or training conversations, so the profile is pulled in whenever the plugin is used.

## Why scripts do the arithmetic

LLMs are good at planning and explaining, and unreliable at multi-step arithmetic over 20+ numbers. Every number a user might act on (calorie targets, daily totals, grocery quantities, trend slopes, stall detection) comes from code with unit tests. The skills tell the model to run the script and present its output. Without code execution, they fall back to the formulas in `formulas.md` and label results as hand-calculated.

## Safety in three layers

1. **Instructions:** `safety.md` is read first by every skill and overrides user requests.
2. **Code:** the scripts refuse when numbers would be inappropriate, so a model that skims the instructions still gets no numbers to show.
   - `targets.py` exits 3 (withheld) when the app profile has `numbersWithheld` (under 18, or `nutritionMode: general`). It caps the deficit at 10% for insulin or sulfonylureas, removes the deficit in pregnancy, and drops the protein target for kidney disease.
   - `macros.py audit --app-profile` also exits 3 then.
   - `checkin.py trends` leaves out weight, waist and labs for those profiles, and reports labs only as in or out of reference range.
3. **Server:** the MCP server sends no calorie, macro, body-weight, waist or lab numbers for those profiles and refuses to log them. The backend stores no targets for them.

## Running everywhere

| | Claude Code | Cowork | Chat (Claude app, claude.ai) |
|---|---|---|---|
| Skills | yes | yes | yes, from the skill's own folder |
| MCP server | loads; sign in with `/mcp` | Connectors tab | Connectors tab |
| Coach agent | yes | yes | ignored |
| Script paths | `${CLAUDE_SKILL_DIR}/scripts/...` | `${CLAUDE_SKILL_DIR}/scripts/...` | `scripts/...` (relative) |

- Skill frontmatter uses only `name`, `description`, `allowed-tools` and `license`.
- `allowed-tools` pre-approves the skill's scripts, scratch writes under `/tmp/metabolift/`, and the read-only metabolift tools. Writes to the app always ask.

## Context budget

`claude plugin details metabolift` reports the always-on tokens (skill and agent descriptions) and the per-invocation cost. References load on demand.
