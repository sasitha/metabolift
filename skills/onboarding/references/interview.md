# Onboarding interview

Four batches, each a single message. Adapt the wording to the conversation, but keep the order. Ask units first only if the user's messages suggest imperial (lb, ft, "pounds").

## Batch 1: basics
> Let's set you up. A few quick basics (skip anything you'd rather not share):
> 1. Age, and sex (used only for the calorie equation)
> 2. Height and current weight (metric or imperial, either is fine)
> 3. Your main goal: **build muscle** (lean bulk), **lose fat while getting stronger** (cut), **both slowly** (recomp), or **stay where you are and get healthier** (maintain)
> 4. Anything else you're aiming for? (e.g. first pull-up, lower waist, more energy)

Defaults: goal `recomp`, `units: metric` unless they used imperial. Sex can be left blank.
If the age is under 18: add `under18`, skip the weight question, and adapt (see `safety.md`).

## Batch 2: health screen
> Now a quick health check, so I can keep things safe. Do any of these apply to you? Reply with the numbers, or "none".
> 1. Diabetes treated with **insulin** or a **sulfonylurea** (e.g. gliclazide, glimepiride)
> 2. Known **heart disease**, chest pain or fainting during exercise, or blood pressure that isn't under control
> 3. **Kidney disease**
> 4. **Pregnant** or had a baby in the last 6 months
> 5. A current or past **eating disorder** or difficult relationship with food
>
> Also, optionally: any family history (e.g. type 2 diabetes, heart disease) or things your doctor has mentioned (e.g. high blood pressure, high cholesterol)?

Map answers to flags per `safety.md`. Family history and risk factors go in `family_history` / `risk_factors` as the user words them. If they answer 5: thank them, set `disordered_eating` and `nutrition_mode: general`, and say plans will focus on regular, balanced meals and strength without numbers. If they already gave a weight, don't repeat it back.

## Batch 3: training
> Training setup:
> 1. Lifting experience: **beginner** (< 6 months consistent), **intermediate**, or **advanced**?
> 2. How many days a week, and how long per session?
> 3. Equipment: **full gym**, **home dumbbells** (what weights?), or **bodyweight only**?
> 4. Any injuries or movements to avoid? And what's your work like (desk job, on your feet, physical)?

Defaults: `beginner`, 3 days, 45 min, `bodyweight`, `desk`.

## Batch 4: food
> Last bit, food:
> 1. How do you eat: omnivore, pescatarian, vegetarian, or vegan? Any foods you avoid or allergies?
> 2. Favourite cuisines? (I'll cook in those styles properly, e.g. real fish sauce for Thai.)
> 3. Do you batch cook (which day?) or cook daily?
> 4. Want a post-workout shake counted in your protein? Do you use an eating window? (Totally optional; off by default.)

Defaults: `omnivore`, no exclusions, `cuisines: []` (varied), `meal_prep: daily`, `shake: false`, `eating_window: off`.
Force `eating_window: off` and say why when the flags include `insulin`, `sulfonylurea`, `pregnancy` or `disordered_eating`.
If they mention a country, store it in `country` (enables local brand suggestions).

## Tone
- Friendly and brief. One-line acknowledgements between batches ("Got it, 3 days at home with dumbbells.").
- Never comment on weight or body shape.
