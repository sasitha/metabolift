---
name: progress-checkin
description: Logs a weekly metabolift check-in to the user's app account (bodyweight, waist, key lifts, energy, sleep, stress, optional fasting glucose or HbA1c), compares it with earlier entries, and makes small, explained adjustments to calories, training volume or exercises, plus stress and sleep support. Use when the user wants to log progress, do a check-in or weekly review, says their weight or a lift has stalled, or asks whether to change their plan.
allowed-tools: Read Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*) Write(/tmp/metabolift/**) mcp__plugin_metabolift_metabolift__get_profile mcp__plugin_metabolift_metabolift__get_progress mcp__plugin_metabolift_metabolift__get_days mcp__plugin_metabolift_metabolift__get_program
license: MIT
---

# Progress check-in

**Scripts** live in this skill's `scripts/` folder. In Claude Code and Cowork run them as `python3 "${CLAUDE_SKILL_DIR}/scripts/<name>.py" ...`; in claude.ai chat run `python3 scripts/<name>.py ...` from this skill's folder. Scratch files go in `/tmp/metabolift/`.

## 0. Connect and load the profile
- Follow [references/shared/connect.md](references/shared/connect.md): call `get_profile`. Not connected → explain how to connect and stop.
- Read [references/shared/safety.md](references/shared/safety.md): it overrides everything. Print its disclaimer once per conversation.
- Save the `get_profile` result to `/tmp/metabolift/profile.json` for the scripts.
- Also read [references/adjustment-rules.md](references/adjustment-rules.md) (when and how to change things) and [references/recovery.md](references/recovery.md) (stress and sleep techniques).
- `numbersWithheld: true`: don't ask for weight, waist or lab values, and don't show weight trends. Check in on lifts, energy, sleep, stress and mood only.

## 1. Collect (one message, all optional)
> Quick check-in: morning weight (ideally a 3-7 day average), waist at the navel, how your main lifts went, energy 1-5, average sleep hours, stress 1-5. If you track them: fasting glucose or a recent HbA1c. Anything else this week (illness, travel, a big deadline)?

Convert their units to metric with `scripts/units.py` (glucose in mg/dL: divide by 18).

## 2. Log (after the user has given the values)
- Weight: `log_weight` with today's date and kg.
- Everything else: `log_checkin` with `waistCm`, `sleepHours`, `energy`, `stress`, `notes`, `fastingGlucoseMmol`, `hba1cPct` as given.
- Lifts come from workouts logged in the app (`get_days` shows them). If they only told you a top set, mention it in `notes`.

## 3. Compare
- `get_progress` with `from` = 6 weeks ago. Save the result to `/tmp/metabolift/progress.json`.
- Run `scripts/checkin.py trends --progress /tmp/metabolift/progress.json --app-profile /tmp/metabolift/profile.json --json`.
- Fewer than 3 weigh-ins over 10+ days: say there isn't enough data for a calorie change yet.

## 4. Decide, using the rules only
Apply [references/adjustment-rules.md](references/adjustment-rules.md) to the script's output. **Never change anything because of a single data point.** Make at most 1-2 changes per check-in.

## 5. Reply (short, no preamble)
1. **This week vs trend**: 3-5 bullets of what moved and what it means.
2. **Changes**: each change with its reason in one line (e.g. "-150 kcal/day: down 0.1%/week over 3 weeks; target -0.25 to -1.0%"). If nothing changes, say "No changes: on track" and why.
3. **Stress and sleep**: one brief question about workload and stress, and 1-2 techniques from `recovery.md` matched to what they reported.
4. **Labs** (only if logged): in or out of the standard reference range. Anything outside: "discuss with your doctor". No interpretation beyond that.
5. Offer to update the meal plan or program if something changed. If calories change and the user agrees, save the new `targets` with `update_profile`.
