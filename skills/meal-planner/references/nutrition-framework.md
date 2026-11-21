# Nutrition framework

These rules apply to every plan. Targets come from `scripts/targets.py` (or `references/shared/formulas.md`). Citations are in `references/shared/sources.md`.

## 1. Energy and protein
- Daily calories within the audit range (target ±100 kcal) on most days. Average the week on target.
- Protein at or above the minimum every day. The upper end (2.2 g/kg) is a ceiling for planning, not a goal.
- **Spread protein**: about `per_meal_g` (≈ 0.4 g/kg) at each of 3-4 eating occasions. Don't load it all into dinner.
- When `shake: true`, include the post-workout shake on training days and count it toward protein.

## 2. Carbohydrates: glucose-friendly by default
- Prefer low-GI, high-fibre carbs: oats, barley, legumes (lentils, chickpeas, beans), bulgur, quinoa, brown or basmati rice, wholewheat pasta cooked al dente, sweet potato with skin, whole fruit.
- Every carb portion comes with protein, fat and fibre (e.g. rice with chicken and vegetables, never rice alone).
- Limit refined starches, sugary drinks, juice, and sweets. Added sugar under target (< 10% of kcal; less is better).
- Cooked-and-cooled rice, potatoes or pasta (reheated is fine) contain more resistant starch, which suits batch cooking.
- Vegetables or protein first, then carbs, is an easy habit that may soften the glucose rise. Suggest it, don't impose it.
- `insulin` / `sulfonylurea` flags: keep carb amounts **consistent day to day** and across meals. No very-low-carb days. No skipped meals. Remind them to run the plan by their diabetes team.

## 3. Fats: heart-healthy
- Main fats: extra-virgin olive oil, rapeseed/canola oil, nuts, seeds, avocado, oily fish (salmon, sardines, mackerel, trout) **2x per week** where the diet allows.
- Saturated fat under the target (< 10% of kcal). Limit butter, ghee, cream, fatty and processed meat, coconut oil, and fried food.
- Avoid processed meat (bacon, ham, sausages, salami) in plans. If the user asks for it, keep it occasional and small.

## 4. Fibre and vegetables
- Fibre ≥ target every day (at least 25 g). Show it in the audit.
- ≥ 2 vegetable servings per day (aim for 4-5 portions of fruit and vegetables combined). A serving is about 80 g, or a cupped handful.
- Include legumes 3-4 times a week.

## 5. Sodium
- Under 2,000 mg sodium/day. Use reduced-salt soy sauce. Rinse tinned beans. Build flavour from acid, herbs, aromatics and spice before salt.
- Fish sauce, soy, miso and stock are salty: use them for authentic flavour, but measure them.

## 6. Cuisine and authenticity
- Cook in the user's cuisines properly: real fish sauce and holy basil for Thai; doubanjiang, Shaoxing wine and Chiu Chow chili oil for Chinese; gochujang and kimchi for Korean; ghee-free tadka with whole spices for South Asian; good olive oil, lemon and herbs for Mediterranean. Name the authentic ingredient first and a substitute second.
- Respect `exclusions` and `allergies` with no exceptions, including hidden sources (fish sauce in Thai dishes, peanuts in satay, gluten in soy sauce: suggest tamari).
- Brands and stores: only when `country` is set, as optional suggestions.

## 7. Recipe card format
```
## <Recipe name>
**Serves**: X | **Prep**: X min | **Cook**: X min | **Batch-friendly**: Yes/No

### Ingredients
- ...

### Steps
1. ...

### Macros per serving
Protein X g | Carbs X g | Fat X g | Fibre X g | X kcal

### Notes
Substitutions, storage, flavour tips.
```
Scale ingredients to the servings in the plan, not to the library's default. In general mode, drop the macros line.

## 8. General mode (`numbersWithheld: true`)
- No calories, macros, grams, portion weights, weight goals or audits.
- Plate model: about half vegetables, a quarter protein, a quarter whole-grain or starchy carbs, plus some healthy fat. Regular meals and snacks, with flexibility and variety.
- Replace the audit with a short **balance check** in words (e.g. "protein at every meal, legumes 3 times, oily fish twice").
- Never use the words diet, cheat, clean/dirty, guilt-free, or burn off.

## 9. Eating window, walks, timing
- `eatingWindow` set: schedule all meals and snacks inside it. If it's `off`, don't impose or suggest one.
- Optionally suggest a **10-20 minute easy walk after meals** (especially the largest meal) as glucose-friendly. Frame it as an option, not a rule.
- Training days: a protein- and carb-containing meal within a few hours either side of the session. Exact timing matters less than daily totals.

## 10. Quality checklist (run before the final, committed plan)
Drafts only need the design rules (protein at every meal, low-GI carbs, vegetables, exclusions, eating window). Run the full list once the menu is committed.
- [ ] Protein ≥ target minimum every day, and spread across meals (shake counted if included)
- [ ] Calories within the audit range, or deviations explained; weekly average on target
- [ ] Fibre ≥ target every day; ≥ 2 vegetable servings every day; legumes 3+ times/week
- [ ] Carbs mostly low-GI and always paired with protein, fat or fibre
- [ ] Heart-healthy fats featured; oily fish 2x/week if the diet allows; saturated fat under target; no processed meat by default
- [ ] Sodium-conscious seasoning
- [ ] No excluded foods or allergens, including hidden sources
- [ ] Cuisine preferences respected with authentic ingredients
- [ ] Eating window respected if set; none imposed if off
- [ ] Batch items labelled, with the reuse days shown
- [ ] Grocery quantities match the plan's servings
- [ ] Safety flags applied (general mode means no numbers; glucose meds mean consistent carbs)
