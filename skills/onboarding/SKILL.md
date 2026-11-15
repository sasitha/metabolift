---
name: onboarding
description: Sets up or updates a metabolift profile through a short, friendly interview (body stats, health screen, training setup, food preferences), saves it locally, and calculates calorie, protein and fibre targets. Use when the user wants to get started with metabolift, set up or edit their fitness and nutrition profile, says "onboard me" or "set me up", or asks to recalculate their targets.
allowed-tools: Read Write(~/.metabolift/**) Edit(~/.metabolift/**) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*) mcp__plugin_metabolift-cloud_metabolift__get_profile
license: MIT
---

# Onboarding

Build the user's profile. Every other metabolift skill depends on it.

Read first: `${CLAUDE_PLUGIN_ROOT}/shared/safety.md` (rules that override everything) and `${CLAUDE_PLUGIN_ROOT}/shared/profile-schema.md` (fields and allowed values). If the metabolift app tools are available, also read `${CLAUDE_PLUGIN_ROOT}/shared/cloud.md`: an existing app profile is the starting point, and the finished profile is saved there too.

## Workflow

1. **Disclaimer.** Print the one-line disclaimer from `safety.md` if it hasn't been shown this session.
2. **Existing profile?** Read `./.metabolift/profile.md`, then `~/.metabolift/profile.md`. If one exists, summarise it in 3-4 lines and ask what to change. Update only those fields, set `updated`, then go to step 5.
3. **Interview** in the batches in [references/interview.md](references/interview.md):
   - At most 4 questions per message, in a warm, plain tone.
   - Run the health screen in batch 2, before the training and food questions, so later questions can adapt.
   - Accept "skip" and use the stated defaults. Never ask the same thing twice.
   - If the screen sets `disordered_eating`, follow disordered-eating mode from here on. Don't ask for weight; it's optional.
4. **Apply the screen.** Set `safety_flags` and `nutrition_mode` exactly as `safety.md` says. Say briefly and kindly what changes and why (e.g. "Because you use insulin, I'll keep carbs consistent and suggest running this by your diabetes team first.").
5. **Save** the profile to `~/.metabolift/profile.md` using [references/profile-template.md](references/profile-template.md). Store height and weight in metric; convert with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/units.py" <value> <from> <to>`. Don't write a project-local `./.metabolift/profile.md` unless the user asks.
   - **No file writes** (e.g. claude.ai, or the user declines): print the filled template in one fenced block. Tell them to save it as `profile.md` and paste it at the start of future chats.
6. **Targets.** Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/targets.py" --profile`.
   - Exit 0: show the table it prints and any notes.
   - Exit 3 (withheld): don't show numbers. Give the general guidance the message describes.
   - Script can't run: calculate by hand from `${CLAUDE_PLUGIN_ROOT}/shared/formulas.md`, show the formula, and label the result an estimate.
7. **Summary.** In under 12 lines: who the plan is for (one sentence), the targets, the 2-3 things that will shape their plans (e.g. "batch cook Sundays, home dumbbells, glucose-friendly carbs"), and next steps:
   - `/metabolift:meal-planner` for a week of meals and a grocery list
   - `/metabolift:strength-program` for a training plan
   - `/metabolift:progress-checkin` once a week

## Rules

- Record only what the user tells you. Never infer conditions, risk factors or family history.
- Don't diagnose or comment on their body. Keep BMI out of the summary unless they ask.
- If the user gives a profile block from a previous chat, use it as the profile.
