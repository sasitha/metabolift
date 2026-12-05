# Example outputs

These samples are illustrative, for a fictional profile: 34-year-old woman, 165 cm, 63 kg, desk job, beginner, 3 days a week with home dumbbells, goal recomp, likes Thai and Mediterranean food, no pork, batch cooks on Sunday. The numbers come from the real scripts.

## Targets (`targets.py`)

```
Basis: 34 y, female, 63.0 kg, activity light, goal recomp
BMR 1330 kcal -> TDEE 1829 kcal -> goal -5%
```

| Target | Daily |
|---|---|
| Calories | 1740 kcal (audit range 1640-1840) |
| Protein | 101-139 g/day, ~25 g per meal |
| Fat | 48-68 g (floor 39 g; saturated < 19 g) |
| Carbs | ~184 g, mostly low-GI and high-fibre |
| Fibre | >= 25 g |
| Added sugar | < 44 g |
| Sodium | < 2000 mg |
| Vegetables | >= 2 servings/day |

## Meal plan (3 days)

| Day | Breakfast | Lunch | Dinner | Snacks/Shake |
|---|---|---|---|---|
| Mon | Protein overnight oats **(B)** | Thai holy basil chicken + brown rice **(B)** | Miso-glazed salmon traybake | Post-workout shake, ½ edamame |
| Tue | Protein overnight oats **(B)** | Thai holy basil chicken **(L)** | Chickpea shakshuka | Post-workout shake |
| Wed | Protein overnight oats **(B)** | Lemon-herb chicken and quinoa salad **(B)** | Spinach dal tadka | Yogurt-walnut pot, edamame |

**Sunday batch:** overnight oats (5 jars, Mon-Fri), pad krapow and rice (4 boxes, Mon-Tue lunches + 2 to freeze), chicken quinoa salad (Wed-Fri lunches, dressing separate).

| Day | Protein (g) | Carbs (g) | Fat (g) | Fibre (g) | kcal | Flags |
|---|---|---|---|---|---|---|
| Mon | 143 | 184 | 56 | 31 | 1748 | ok |
| Tue | 136 | 167 | 54 | 30 | 1641 | ok |
| Wed | 140 | 201 | 58 | 39 | 1815 | ok |
| **Weekly avg** | **140** | **184** | **56** | **33** | **1735** | ok |

Optional: a 10-20 minute easy walk after lunch or dinner helps keep post-meal glucose steady.

### Grocery list (excerpt, offline fallback from `macros.py grocery`)

**Proteins**
- chicken breast: 150 g
- chicken thighs, skinless boneless: 300 g
- salmon fillets: 130 g

**Produce**
- bird's eye chillies: 2
- broccoli: 150 g
- green beans: 150 g
- holy basil (or Thai basil): 1 bunch

**Condiments, sauces & spices**
- fish sauce: 1 tbsp
- oyster sauce: 1 tbsp
- white (shiro) miso: 1 tbsp

## Session card: Full body A (45 min)

Warm-up (6 min): brisk walk or march in place 3 min · hip flexor stretch · open books · goblet squat ramp 2 x 8 light.

| Exercise | Sets x Reps | RIR | Rest | Cue | Swap |
|---|---|---|---|---|---|
| Goblet squat to box | 3 x 8-12 | 2-3 | 2 min | sit back to the box, knees track toes | box squat (bodyweight) |
| DB floor press | 3 x 8-12 | 2 | 2 min | 2 s lowering, elbows ~45° | incline push-up |
| One-arm DB row | 3 x 10-12 / side | 2 | 90 s | pull the elbow to the hip | towel row on a door |
| DB Romanian deadlift | 3 x 8-12 | 2-3 | 2 min | hips back, flat back, feel the hamstrings | single-leg RDL (bodyweight) |
| Suitcase carry | 3 x 30 m / side | - | 60 s | tall, don't lean | backpack carry |

Swaps for the left knee: box squat to a pain-free depth; reverse lunges replaced with step-ups to a low step.

**Progression:** when all sets reach 12 reps at RIR 2, add the next dumbbell (+1-2 kg) and go back to 8 reps. Once the 20 kg dumbbells are maxed: slower lowering, then pauses, then single-leg variations. Deload in week 6 (half the sets, RIR 4).

## Check-in

```
Check-ins: 4 total, 4 in the last 21 days
Weight trend: -0.01 kg/week (-0.01% BW/week) over 21 days, 80.0 -> 79.9 kg; goal band -1.0..-0.25%: above_band -> suggest -150 kcal/day
Lift goblet squat: best 29.3, latest 28.6, 2 session(s) since best (STALLED)
fasting_glucose_mmol: 5.8 on 2026-01-22 (above reference 3.9-5.5 mmol/L) Outside the standard reference range: discuss with your doctor.
Averages: sleep 6.3 h, stress 4.0/5 | sleep below 7 h | stress high
```

**What the skill says:**
- **Changes:** sleep first. Average sleep is 6.3 h and stress is high, so there's no extra training volume this week and no calorie cut yet. Goblet squat moves to 4 x 8 at 20 kg for two weeks (it has stalled for 2 sessions). If weight is still flat in 2 weeks once sleep improves, drop 150 kcal/day.
- **Labs:** the fasting glucose of 5.8 mmol/L is above the standard reference range. Worth discussing with your doctor.
- **Stress and sleep:** try 3-5 physiological sighs before big meetings, and a fixed wake time this week.
