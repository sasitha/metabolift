# Adjustment rules

These rules are deterministic, and `scripts/checkin.py` implements the numeric parts. Explain every change in one line, with its reason.

## Principles
- **One data point is noise.** Daily weight moves 0.5-2 kg with water, salt, carbs, stress and the menstrual cycle. Only a 2-3 week trend counts.
- **Change one or two things at a time**, then give each change 2 weeks before judging it.
- **Recovery first.** Before changing training, check sleep, stress, food and illness.

## Weight trend → calories
Needs **≥ 3 weigh-ins spanning ≥ 10 days** (`weight.status == "ok"`). Otherwise, no calorie change.

| Goal | Expected change, % body weight per week | Below band | Above band |
|---|---|---|---|
| cut | -1.0 to -0.25 | losing too fast: **+150 kcal/day** | losing too slowly or not at all: **-150 kcal/day** |
| recomp / maintain | -0.25 to +0.25 | **+150 kcal/day** | **-150 kcal/day** |
| lean bulk | +0.1 to +0.5 | **+150 kcal/day** | gaining too fast: **-150 kcal/day** |

Then check the result against the safety rules:
- Never go below the floor from `targets.py` (BMR, or 1,200 / 1,500 kcal).
- `insulin` / `sulfonylurea`: don't make the change yourself. Present it as "something to discuss with your diabetes team", because calorie and carb changes can affect medication needs.
- `pregnancy`: no deficit adjustments.
- Before cutting calories, check the waist: if weight is flat but waist is down ≥ 1 cm and lifts are rising (recomp), it's working. Don't cut.
- Lose more than 1% body weight per week for 2+ weeks while cutting: raise calories, and check energy, sleep and training performance.

## Lifts → training
From `lifts[].stalled` (2+ sessions without beating the best e1RM, or best reps for bodyweight lifts):
1. One lift stalled, recovery fine: change its rep scheme or reset the load by 10%. See programming.md §"When a lift stalls".
2. Stalled again after 2 weeks: swap the variation for 4-6 weeks.
3. 2+ lifts stalled, or energy ≤ 2/5 for 2 weeks: **deload this week**, then continue.
4. Everything progressing and recovery good: no change. Optionally add 1 set to a lagging muscle group (intermediate+).

## Recovery signals
- Average sleep < 7 h (`sleep_short`): sleep comes before more training volume. Use recovery.md techniques. Don't add volume this week.
- Average stress ≥ 4/5 (`stress_high`): keep training, but at the low end of volume (e.g. 2 sets instead of 3), add walks, and use breathing techniques.
- Illness: skip intense training until symptoms ease; easy walks are fine. After fever, ease back in.

## Labs (if logged)
- Report only "within" or "outside the standard reference range" (from `checkin.py`). Outside: "worth discussing with your doctor".
- Fasting glucose below 3.9 mmol/L, or symptoms of low blood sugar: follow their care plan and contact their clinician.
- Never diagnose, and never adjust medication.

## General mode
Ignore weight-based rules. Use the lift, energy, sleep and stress rules only. Celebrate strength, consistency and energy.

## Log format
```markdown
## 2026-01-15
- weight_kg: 81.4
- waist_cm: 84
- energy: 4
- sleep_h: 6.8
- stress: 3
- fasting_glucose_mmol: 5.2
- lifts: goblet squat 24x10; db bench press 20x8; one-arm row 24x10
- notes: busy deadline week
```
