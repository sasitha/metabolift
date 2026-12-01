---
name: strength-program
description: Designs strength training programs matched to the user's metabolift profile (experience, days per week, session length, equipment, injuries), with progression and deload rules, zone 2 cardio for heart and metabolic health, and desk-worker exercise snacks, and saves the agreed program to their metabolift app. Use when the user asks for a workout plan, training program, gym or home routine, dumbbell or bodyweight workouts, how to progress or break a plateau, or how to fit in cardio, or wants to add exercises to their workout library.
allowed-tools: Read Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*) Write(/tmp/metabolift/**) mcp__plugin_metabolift_metabolift__get_profile mcp__plugin_metabolift_metabolift__get_program mcp__plugin_metabolift_metabolift__list_exercises mcp__plugin_metabolift_metabolift__get_progress mcp__plugin_metabolift_metabolift__get_days
license: MIT
---

# Strength program

**Scripts** live in this skill's `scripts/` folder. In Claude Code and Cowork run them as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" ...`; in claude.ai chat run `python3 scripts/<name>.py ...` from this skill's folder. Scratch files go in `/tmp/metabolift/`.

## 0. Connect and load the profile
- Follow [references/shared/connect.md](references/shared/connect.md): call `get_profile`. Not connected → explain how to connect and stop.
- Read [references/shared/safety.md](references/shared/safety.md): it overrides everything. Print its disclaimer once per conversation.
- Save the `get_profile` result to `/tmp/metabolift/profile.json` for the scripts.
- Also read [references/programming.md](references/programming.md) (split choice, sets/reps/RIR, progression, deloads, templates), [references/exercise-library.md](references/exercise-library.md) (exercises by pattern, with gym / dumbbell / bodyweight swaps and injury substitutions) and [references/cardio-and-desk.md](references/cardio-and-desk.md) (zone 2, intervals, exercise and mobility snacks).
- Current program: `get_program`. If the user wants changes, start from it rather than from scratch. Recent bests: `get_progress`.
- Apply flags before programming:
  - `heart`: clinician clearance first. Until then, walking and light activity only.
  - `pregnancy`: pregnancy adaptations.
  - `insulin` / `sulfonylurea`: training-day glucose notes.
  - `nutritionMode: general`: frame goals around strength and energy, not body shape or calories burned.

## 1. Build
1. Pick the split from the programming table, using `experience`, `trainingDaysPerWeek` and `minutesPerSession`.
2. Fill each session from the templates. Choose every exercise from the user's `equipment` column, then apply the injury substitutions.
3. Set sets, reps, RIR, rest and tempo cues from the programming rules. Keep sessions within the time, using supersets when it's short.
4. Add cardio so weekly moderate minutes (zone 2 plus brisk walks) reach **≥ 150**, with strength on **≥ 2 days** (WHO 2020). Add intervals only for intermediate+ trainees without the `heart` flag.
5. `workPattern: desk`: add exercise snacks and mobility snacks from the cardio-and-desk reference.
6. State the progression method, when to deload, and what to do when a lift stalls. Mention that `/metabolift:progress-checkin` tracks stalls.

## 2. Output (no preamble)
1. **Weekly table**: Day | Session | Cardio | Desk snacks. One row per day, rest days included.
2. **Session cards**: warm-up, then a table: Exercise | Sets x Target (reps, time or distance) | RIR | Rest | Cue | Swap. List swaps in the gym / dumbbell / bodyweight order the user can use.
3. **Progression**: 3-5 bullets (double progression, increments, deload week, stall plan).
4. **Cardio and desk extras**: weekly minutes summary and 3-4 specific snacks.

Then ask whether to save it to their metabolift app.

## 3. Save (after the user agrees)
- Map each exercise to an id from `list_exercises` (search by name or muscle; the user's own exercises come first). If nothing matches, add it to their workout library with `save_exercises` (below) in the same step, then use its id.
- `save_program` with the whole program: `name`, `weeks`, `startDate`, `deloadWeek`, and `days` (`key`, `name`, `weekday`, `exercises` with `exerciseId`, `sets`, `track`, its target range, `restSec`). `track` says what a set logs: `reps` (the default, with `repsMin`/`repsMax`), `time` for holds, walks and zone 2 (`durationSecMin`/`durationSecMax` in seconds), or `distance` for carries and sled work (`distanceMMin`/`distanceMMax` in metres). Set `weighted: true` for loaded holds and carries. Use `repsNote` only for targets with no number ("AMRAP"). Changing the active program: pass its `programId` and `expectedVersion` from `get_program`.
- On a version conflict, re-read with `get_program`, show what changed in the app, and ask before saving again.

## Add exercises to the workout library
When the user wants an exercise the app doesn't have ("add incline walks", "my gym has a sled") or a program needs one:
1. `list_exercises` with a `q`: use what's there (built-in or theirs) rather than adding a near-duplicate.
2. Propose each new one in a line: name, main muscle, equipment, what a set records (reps, time or distance), and a one-line how-to.
3. When they agree, call `save_exercises` with up to 25: `exerciseId` a slug from the name, `name`, `muscle`, `equipment`, `track` (`time` for holds, walks and zone 2; `distance` for carries and sled work), `weighted` for loaded time or distance work, `perSide` for single-arm or single-leg work, and `notes` with the cues.
4. Say they're in the app's exercise list and can go into programs.

Before replying, check that:
- every exercise matches their equipment and avoids listed injuries
- the sessions fit the time
- cardio reaches ≥ 150 min/week
- strength runs on ≥ 2 days
- the safety flags are applied
