<!-- Generated from shared/formulas.md by tools/build_skills.py. Edit the source, not this copy. -->
# Formulas (fallback when scripts can't run)

Use `scripts/targets.py` whenever code execution is available. When it isn't, calculate by hand with these formulas. Show the working and label the results estimates. The safety rules in `safety.md` still apply: no numbers when the app profile says `numbersWithheld: true` (under 18, or `nutritionMode: general`).

**BMR (Mifflin-St Jeor)**
- male: 10 x kg + 6.25 x cm - 5 x age + 5
- female: 10 x kg + 6.25 x cm - 5 x age - 161
- not specified: use -78 (midpoint)

**TDEE** = BMR x activity factor: sedentary 1.2 · light 1.375 · moderate 1.55 · active 1.725 · very active 1.9.
If no activity level is set: desk job with 0-1 training days = sedentary, 2-3 = light, 4-5 = moderate, 6+ = active (one level higher for non-desk work).

**Goal calories** = TDEE x (1 + adjustment): cut -20% · recomp -5% · maintain 0 · lean bulk +10%.
- `insulin` / `sulfonylurea`: deficit no larger than -10%.
- `pregnancy`: no deficit.
- Floor: never below the larger of BMR and 1,500 (male) / 1,200 (female) / 1,350 (not specified).
- Round to the nearest 10. The audit range is ±100 kcal.

**Protein** 1.6-2.2 g/kg/day, about 0.4 g/kg per meal. If BMI ≥ 30, use the weight at BMI 25 for their height (25 x m²). `kidney`: no target; refer to their clinician.

**Fat** 25-35% of calories (g = kcal x % / 9), floor = max(0.6 g/kg, 20% of kcal). Saturated fat < 10% of kcal.

**Carbs** = remaining calories / 4, using the protein midpoint and 30% fat. Mostly low-GI, high-fibre sources.

**Fibre** ≥ max(25 g, 14 g per 1,000 kcal). **Added sugar** < 10% of kcal (g = kcal x 0.10 / 4). **Sodium** < 2,000 mg. **Vegetables** ≥ 2 servings/day.

**Worked example** (40 y male, 182 cm, 84 kg, light activity, recomp):
- BMR = 840 + 1,137.5 - 200 + 5 = 1,782.5
- TDEE = 1,782.5 x 1.375 ≈ 2,451
- x 0.95 ≈ 2,328, rounded to 2,330 kcal
- Protein 134-185 g. Fibre ≥ 33 g.
