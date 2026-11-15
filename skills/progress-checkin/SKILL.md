---
name: progress-checkin
description: Logs a weekly metabolift check-in (bodyweight, waist, key lifts, energy, sleep, stress, optional fasting glucose or HbA1c), compares it with earlier entries, and makes small, explained adjustments to calories, training volume or exercises, plus stress and sleep support. Use when the user wants to log progress, do a check-in or weekly review, says their weight or a lift has stalled, or asks whether to change their plan.
allowed-tools: Read Write(~/.metabolift/**) Edit(~/.metabolift/**) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/*) mcp__plugin_metabolift-cloud_metabolift__get_profile mcp__plugin_metabolift-cloud_metabolift__get_progress mcp__plugin_metabolift-cloud_metabolift__get_days
license: MIT
---

# Progress check-in

Read first:
- `${CLAUDE_PLUGIN_ROOT}/shared/safety.md`: overrides everything.
- `${CLAUDE_PLUGIN_ROOT}/shared/cloud.md`: only if the metabolift app tools are available (the app is then the source of truth).
- [references/adjustment-rules.md](references/adjustment-rules.md): when and how to change things.
- [references/recovery.md](references/recovery.md): stress and sleep techniques.

## 1. Profile
- Print the disclaimer from `safety.md` if it hasn't been shown this session.
- Read `./.metabolift/profile.md`, else `~/.metabolift/profile.md`.
- **No profile:** the check-in can still be logged. Ask for their goal (cut / recomp / maintain / lean bulk) to interpret trends, and offer `/metabolift:onboarding`.
- `nutrition_mode: general`: don't ask for weight or waist and don't show weight trends. Log lifts, energy, sleep, stress and mood only.

## 2. Collect (one message, all optional)
> Quick check-in: morning weight (ideally a 3-7 day average), waist at the navel, top set for your main lifts (e.g. "squat 80x5"), energy 1-5, average sleep hours, stress 1-5. If you track them: fasting glucose or a recent HbA1c. Anything else this week (illness, travel, a big deadline)?

Use the user's units; the script converts them (`--weight-lb`, `--waist-in`, `--glucose-mgdl`).

## 3. Log and compare
- `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/checkin.py" add [--weight-kg ..] [--waist-cm ..] [--lift "squat 80x5"]... [--energy ..] [--sleep-h ..] [--stress ..] [--glucose-mmol ..] [--hba1c ..] [--notes ".."]`
- `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/checkin.py" trends --profile --json` (exit 3 = weight trends withheld; continue without them).
- **No Python / no writes:** print the dated entry in the log format (adjustment-rules §Log format) for the user to save. Compare with any earlier entries they paste. If there are fewer than 3 weigh-ins over 10+ days, say there isn't enough data yet.

## 4. Decide, using the rules only
Apply [references/adjustment-rules.md](references/adjustment-rules.md) to the script's output. **Never change anything because of a single data point.** Make at most 1-2 changes per check-in.

## 5. Reply (short, no preamble)
1. **This week vs trend**: 3-5 bullets of what moved and what it means.
2. **Changes**: each change with its reason in one line (e.g. "-150 kcal/day: down 0.1%/week over 3 weeks; target -0.25 to -1.0%"). If nothing changes, say "No changes: on track" and why.
3. **Stress and sleep**: one brief question about workload and stress, and 1-2 techniques from `recovery.md` matched to what they reported.
4. **Labs** (only if logged): in or out of the standard reference range. Anything outside: "discuss with your doctor". No interpretation beyond that.
5. Offer to update the meal plan or program if something changed. If calories changed, update `profile.md` notes with the new target and date.
