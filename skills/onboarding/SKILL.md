---
name: onboarding
description: Connects Claude to the user's metabolift account and sets up or updates their profile through a short, friendly interview (body stats, health screen, training setup, food preferences), calculates calorie, protein and fibre targets, and saves it all to the app. Use when the user wants to get started with metabolift, connect or sign in to metabolift, set up or edit their fitness and nutrition profile, says "onboard me" or "set me up", or asks to recalculate their targets.
allowed-tools: Read Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*) Write(/tmp/metabolift/**) mcp__plugin_metabolift_metabolift__get_profile
license: MIT
---

# Onboarding

Set up the user's metabolift profile. Every other metabolift skill reads it from the app.

**Scripts** live in this skill's `scripts/` folder. In Claude Code and Cowork run them as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" ...`; in claude.ai chat run `python3 scripts/<name>.py ...` from this skill's folder. Scratch files go in `/tmp/metabolift/`.

## 0. Connect
- Follow [references/shared/connect.md](references/shared/connect.md): call `get_profile`. Not connected → explain how to connect and stop.
- Read [references/shared/safety.md](references/shared/safety.md) (rules that override everything) and [references/shared/profile-schema.md](references/shared/profile-schema.md) (app fields and values). Print the disclaimer from `safety.md` once per conversation.

## 1. Existing profile
If `get_profile` returned a profile: summarise it in 3-4 lines (no body comments) and ask what to change. Send only the changed fields with `update_profile`. If the change touches health (a new condition, pregnancy, medication), re-run the health screen from batch 2 first. Then go to step 4.

## 2. Interview (profile not found)
Use the batches in [references/interview.md](references/interview.md):
- At most 4 questions per message, warm and plain.
- Run the health screen in batch 2, before the training and food questions, so later questions can adapt.
- Accept "skip" and use the stated defaults. Never ask the same thing twice.
- If the screen sets `disordered_eating`, follow disordered-eating mode from here on and don't ask for weight.

## 3. Apply the screen
Set `safetyFlags` and `nutritionMode` exactly as `safety.md` says. Say briefly and kindly what changes and why (e.g. "Because you use insulin, I'll keep carbs steady and suggest running this by your diabetes team first."). Store height and weight in metric; convert with `scripts/units.py <value> <from> <to>`.

## 4. Targets
Write the profile as `{"profile": {...}}` to `/tmp/metabolift/profile.json` and run `scripts/targets.py --app-profile /tmp/metabolift/profile.json --json`.
- Exit 0: keep `calories` = `kcal.target`, `proteinG` = `protein.min_g`, `carbsG` = `carbs_g`, `fatG` = the low end of `fat.range_g`, `fibreG` = `fibre_min_g`. Show the table the script prints without `--json`.
- Exit 3 (withheld): no numbers at all. Give the general guidance the message describes.
- Script can't run: calculate from [references/shared/formulas.md](references/shared/formulas.md), show the working, and label the results estimates.

## 5. Save
- New profile: `save_profile` with `profile`, `targets` (left out when withheld) and `firstName` if they gave one. If it says a profile already exists, use `update_profile` instead.
- Existing profile: `update_profile` with the changed fields, plus `targets` if they were recalculated and the user agrees.
- Saving needs the user's go-ahead. Tell them it's now in their metabolift app.

## 6. Summary
In under 12 lines: who the plan is for (one sentence), the targets (unless withheld), the 2-3 things that will shape their plans (e.g. "batch cook Sundays, home dumbbells, glucose-friendly carbs"), and next steps:
- `/metabolift:meal-planner` for a week of meals and a grocery list
- `/metabolift:strength-program` for a training plan
- `/metabolift:progress-checkin` once a week

## Rules
- Record only what the user tells you. Never infer conditions, risk factors or family history.
- Don't diagnose or comment on their body. Keep BMI out of the summary unless they ask.
