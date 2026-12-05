# Onboarding interview

Four batches, each a single message. Adapt the wording to the conversation, but keep the order. Ask units first only if the user's messages suggest imperial (lb, ft, "pounds").

## Batch 1: basics
> Let's set you up. A few quick basics (skip anything you'd rather not share):
> 1. Age, and sex (used only for the calorie equation)
> 2. Height and current weight (metric or imperial, either is fine)
> 3. Your main goal: **build muscle**, **lose fat while getting stronger**, **both slowly** (recomp), **stay where you are and perform**, or **just eat healthier**
> 4. Anything else you're aiming for? (e.g. first pull-up, lower waist, more energy)

Map to `goal`: build muscle → `muscle`, lose fat → `lose`, both slowly → `recomp`, stay and perform → `maintain`, eat healthier → `healthy`. Defaults: `recomp`, `units: metric` unless they used imperial. `sex`: `f`, `m`, or `x` if they skip it.
If the age is under 18: skip the weight question and adapt (see `safety.md`); the app adds `under18` and withholds numbers.

## Batch 2: health screen
> Now a quick health check, so I can keep things safe. Do any of these apply to you? Reply with the numbers, or "none".
> 1. Diabetes treated with **insulin** or a **sulfonylurea** (e.g. gliclazide, glimepiride)
> 2. Known **heart disease**, chest pain or fainting during exercise, or blood pressure that isn't under control
> 3. **Kidney disease**
> 4. **Pregnant** or had a baby in the last 6 months
> 5. A current or past **eating disorder** or difficult relationship with food
>
> Also, optionally: any family history (e.g. type 2 diabetes, heart disease) or things your doctor has mentioned (e.g. high blood pressure, high cholesterol)?

Map answers to `safetyFlags` per `safety.md` (1 → `insulin` or `sulfonylurea`, 2 → `heart`, 3 → `kidney`, 4 → `pregnancy`, 5 → `disordered_eating`). Family history and risk factors go in `familyHistory` / `riskFactors` as the user words them. If they answer 5: thank them, set `disordered_eating` and `nutritionMode: general`, and say plans will focus on regular, balanced meals and strength without numbers. Leave out any weight they gave. Offer anyone else number-free mode too (`nutritionMode: general`) if they'd rather not see calories or weigh in.

## Batch 3: training
> Training setup:
> 1. Lifting experience: **new** (under about a year of consistent training), **1-3 years**, or **3+ years**?
> 2. How many days a week, and how long per session?
> 3. Equipment: **full gym**, **home dumbbells** (what weights?), or **bodyweight only**?
> 4. Any injuries or movements to avoid? And what's your work like (desk job, on your feet, physical)?

Map to `experience` `new` / `mid` / `adv`, `trainingDaysPerWeek`, `minutesPerSession`, `equipment` (`full_gym`, `home_dumbbells`, `bodyweight`; details in `equipmentNotes`), `injuries`, `workPattern`. Defaults: `new`, 3 days, 45 min, `bodyweight`, `desk`.

## Batch 4: food
> Last bit, food:
> 1. How do you eat: omnivore, pescatarian, vegetarian, or vegan? Any foods you avoid or allergies?
> 2. Favourite cuisines? (I'll cook in those styles properly, e.g. real fish sauce for Thai.)
> 3. Do you batch cook (which day?) or cook daily?
> 4. Want a post-workout shake counted in your protein? Do you use an eating window? (Totally optional; off by default.)

Map to `dietaryPattern`, `exclusions`, `allergies`, `cuisines`, `mealPrep` and `batchDay`, `shake`, `eatingWindow`. Defaults: `omnivore`, no exclusions, `cuisines: []` (varied), `mealPrep: daily`, `shake: false`, `eatingWindow: off`.
Force `eatingWindow: off` and say why when the flags include `insulin`, `sulfonylurea`, `pregnancy` or `disordered_eating`.
If they mention a country, store it in `country` (enables local brand suggestions).

## Tone
- Friendly and brief. One-line acknowledgements between batches ("Got it, 3 days at home with dumbbells.").
- Never comment on weight or body shape.
