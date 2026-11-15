# Architecture

## Components

| Layer | Files | Role |
|---|---|---|
| Manifests | `.claude-plugin/plugin.json`, `marketplace.json` | The repo is both the plugin (`source: "./"`) and its own marketplace, named `metabolift`. |
| Skills | `skills/<name>/SKILL.md` + `references/` | Lean workflow instructions (about 40-50 lines each). Detail loads only when a skill runs. Invoked as `/metabolift:<name>` or automatically from their descriptions. |
| Agent | `agents/coach.md` | Optional router for multi-step requests. Preloads the four skills and orders them (check-in, then training, then food). |
| Shared rules | `shared/safety.md`, `profile-schema.md`, `formulas.md`, `sources.md` | One source of truth that every skill reads, via `${CLAUDE_PLUGIN_ROOT}/shared/...`. |
| Scripts | `scripts/*.py` | Deterministic calculators, standard library only, each with a CLI and tests. |
| Data | `skills/meal-planner/references/recipes.json` | Recipe source of truth. `recipe-library.md` is generated from it. |
| Contract | `contract/profile.schema.json`, `profile-cases.json` | The profile's wire format and safety rules shared with the metabolift backend, which keeps a tested copy. |
| Cloud sync (optional) | `cloud/` (plugin `metabolift-cloud`), `shared/cloud.md` | A separate plugin in the same marketplace that declares the app's remote MCP server (OAuth via Cognito). The skills use its tools only when they're available, so the base plugin stays local. |
| User state | `~/.metabolift/profile.md`, `log.md`, `plans/`, `program-*.md` | Human-readable Markdown owned by the user. |

## Data flow

1. **Onboarding** interviews the user, applies the safety screen, writes `profile.md`, and runs `targets.py --profile`.
2. **Meal planner** reads the profile and targets, chooses recipes with `macros.py list`, and shows a draft menu that the user refines over a few rounds. Only once the user commits does it write `plans/<date>.json` and run `macros.py audit` (repeating until no day is flagged) and `macros.py grocery`, so no balancing or shopping list is built for a menu that's still changing.
3. **Strength program** reads the profile and builds from `programming.md`, `exercise-library.md` and `cardio-and-desk.md`.
4. **Progress check-in** appends to `log.md` with `checkin.py add`, reads `checkin.py trends`, and applies `adjustment-rules.md`.

## Why scripts do the arithmetic

LLMs are good at planning and explaining, and unreliable at multi-step arithmetic over 20+ numbers. Every number a user might act on (calorie targets, daily totals, grocery quantities, trend slopes, stall detection) comes from code with unit tests. The skills tell the model to run the script and present its output. When Python isn't available (claude.ai chat), they fall back to the formulas in `shared/formulas.md` and label results as hand-calculated.

## Safety in two layers

1. **Instructions:** `shared/safety.md` is read first by every skill and overrides user requests.
2. **Code:** the scripts refuse when numbers would be inappropriate, so a model that skims the instructions still gets no numbers to show.
   - `targets.py` exits 3 (withheld) for under-18s and `nutrition_mode: general`. It caps the deficit at 10% for insulin or sulfonylureas, removes the deficit in pregnancy, and drops the protein target for kidney disease.
   - `macros.py audit --profile` also exits 3 in general mode.
   - `checkin.py trends --profile` withholds weight trends in general mode. It reports labs only as in or out of reference range.

The eval suite covers both safety paths that need judgement: insulin and disordered eating.

## Profile location

The plugin docs recommend `${CLAUDE_PLUGIN_DATA}` (`~/.claude/plugins/data/<id>/`) for plugin state. metabolift uses `~/.metabolift/` instead because:
- **It's the user's data**, not plugin cache. It should be easy to find, edit, back up, and delete.
- **It survives uninstalling and reinstalling**, and is the same path whichever marketplace or `--plugin-dir` the plugin comes from. `CLAUDE_PLUGIN_DATA` is keyed by the `plugin@marketplace` id.
- **The project-local override** (`./.metabolift/`) gives evals a way to seed a profile: scaffold scripts can only write to the run's workspace.

## Portability

- Skill frontmatter uses only `name`, `description`, `allowed-tools` and `license`, the fields claude.ai skill uploads accept.
- `allowed-tools` pre-approves only `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*` and writes under `~/.metabolift/`.
- Without file writes, onboarding prints a paste-back profile block, and the check-in prints the log entry to save.

## Context budget

`claude plugin details metabolift` reports about 509 always-on tokens (skill and agent descriptions) and 470-810 tokens per skill invocation. References load on demand.
