---
name: strength-program
description: Designs strength training programs matched to the user's metabolift profile (experience, days per week, session length, equipment, injuries), with progression and deload rules, zone 2 cardio for heart and metabolic health, and desk-worker exercise snacks. Use when the user asks for a workout plan, training program, gym or home routine, dumbbell or bodyweight workouts, how to progress or break a plateau, or how to fit in cardio.
allowed-tools: Read Write(~/.metabolift/**) Edit(~/.metabolift/**) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*) mcp__plugin_metabolift-cloud_metabolift__get_profile mcp__plugin_metabolift-cloud_metabolift__get_progress
license: MIT
---

# Strength program

Read first:
- `${CLAUDE_PLUGIN_ROOT}/shared/safety.md`: overrides everything.
- `${CLAUDE_PLUGIN_ROOT}/shared/cloud.md`: only if the metabolift app tools are available (the app is then the source of truth).
- [references/programming.md](references/programming.md): split choice, sets/reps/RIR, progression, deloads, templates.
- [references/exercise-library.md](references/exercise-library.md): exercises by pattern, with gym / dumbbell / bodyweight swaps and injury substitutions.
- [references/cardio-and-desk.md](references/cardio-and-desk.md): zone 2, intervals, exercise and mobility snacks.

## 1. Profile
- Print the disclaimer from `safety.md` if it hasn't been shown this session.
- Read `./.metabolift/profile.md`, else `~/.metabolift/profile.md`.
- **No profile:** offer `/metabolift:onboarding`. If the user wants a plan now, ask only for: experience, days/week and minutes, equipment, injuries, work pattern, plus the heart / pregnancy screen questions from `safety.md`. Ask these in one message.
- Apply flags before programming:
  - `heart`: clinician clearance first. Until then, walking and light activity only.
  - `pregnancy`: pregnancy adaptations.
  - `insulin` / `sulfonylurea`: training-day glucose notes.
  - `nutrition_mode: general`: frame goals around strength and energy, not body shape or calories burned.

## 2. Build
1. Pick the split from the programming table, using experience, days and minutes.
2. Fill each session from the templates. Choose every exercise from the user's equipment column, then apply the injury substitutions.
3. Set sets, reps, RIR, rest and tempo cues from the programming rules. Keep sessions within `minutes_per_session`, using supersets when time is short.
4. Add cardio so weekly moderate minutes (zone 2 plus brisk walks) reach **≥ 150**, with strength on **≥ 2 days** (WHO 2020). Add intervals only for intermediate+ trainees without the `heart` flag.
5. `work_pattern: desk`: add exercise snacks and mobility snacks from the cardio-and-desk reference.
6. State the progression method, when to deload, and what to do when a lift stalls. Mention that `/metabolift:progress-checkin` tracks stalls.

## 3. Output (no preamble)
1. **Weekly table**: Day | Session | Cardio | Desk snacks. One row per day, rest days included.
2. **Session cards**: warm-up, then a table: Exercise | Sets x Reps | RIR | Rest | Cue | Swap. List swaps in the gym / dumbbell / bodyweight order the user can use.
3. **Progression**: 3-5 bullets (double progression, increments, deload week, stall plan).
4. **Cardio and desk extras**: weekly minutes summary and 3-4 specific snacks.
5. Offer a printable version: write it to `~/.metabolift/program-<YYYY-MM-DD>.md` (one page per session). If writes aren't available, give it as one Markdown block.

Before replying, check that:
- every exercise matches their equipment and avoids listed injuries
- the sessions fit the time
- cardio reaches ≥ 150 min/week
- strength runs on ≥ 2 days
- the safety flags are applied
