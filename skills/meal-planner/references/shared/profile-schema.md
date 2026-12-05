<!-- Generated from shared/profile-schema.md by tools/build_skills.py. Edit the source, not this copy. -->
# Profile (metabolift app)

The profile lives in the user's metabolift account. Read it with `get_profile`, create it with `save_profile` (after onboarding), and change it with `update_profile` (send only the fields the user changed). There is no local profile file.

`get_profile` returns `{ profile, targets, numbersWithheld, firstName?, ... }`. Fields are camelCase. Every field is optional because onboarding steps can be skipped. Height and weight are always metric; convert for display with `scripts/units.py` if `units` is `imperial`.

| Field | Values | Notes |
|---|---|---|
| `goal` | `muscle` \| `recomp` \| `lose` \| `maintain` \| `healthy` | muscle = lean bulk; lose = fat loss; healthy = eat better at maintenance. |
| `goalNotes` | text | e.g. "first pull-up; lower waist". Also where a diet-controlled condition is noted. |
| `sex` | `f` \| `m` \| `x` | For the BMR equation only. `x` uses the midpoint. |
| `age` | 13-100 | Under 18 adds `under18` automatically and withholds numbers. |
| `heightCm`, `weightKg` | numbers | Not asked in number-free mode. |
| `units` | `metric` \| `imperial` | Display preference. |
| `country` | text | Enables local store and brand suggestions. |
| `experience` | `new` \| `mid` \| `adv` | new: under about a year of consistent lifting. |
| `trainingDaysPerWeek` | 0-7 | |
| `minutesPerSession` | 10-240 | |
| `equipment` | `full_gym` \| `home_dumbbells` \| `bodyweight` | Details in `equipmentNotes`. |
| `injuries` | list | e.g. `["left knee: avoid deep lunges"]`. |
| `activityLevel` | `sedentary` \| `light` \| `moderate` \| `active` \| `very_active` | If empty, `targets.py` estimates it from `workPattern` and training days. |
| `workPattern` | `desk` \| `standing` \| `manual` \| `shift` | |
| `familyHistory`, `riskFactors` | lists | User-stated only. Never inferred. |
| `safetyFlags` | list from `insulin`, `sulfonylurea`, `heart`, `kidney`, `pregnancy`, `under18`, `disordered_eating` | The health screen. See `safety.md`. |
| `nutritionMode` | `numbers` \| `general` | `general` = number-free. Forced by `disordered_eating`; anyone can choose it. |
| `dietaryPattern` | `omnivore` \| `pescatarian` \| `vegetarian` \| `vegan` | The web app's `diets` labels (e.g. Halal, Dairy-free) may also be present. |
| `exclusions`, `allergies` | lists | Also check the web app's free-text `avoid`. Use the allergen names in `recipes.json` where they match. |
| `cuisines` | list | e.g. `["thai", "mediterranean"]`. |
| `eatingWindow` | `off` \| `"HH:MM-HH:MM"` | Only if the user asks for one. Forced `off` with insulin, sulfonylurea, pregnancy or disordered eating. |
| `mealPrep` | `batch` \| `daily` \| `mixed` | The web app's `batchCook` true/false may be present instead. |
| `batchDay` | weekday | e.g. `sunday`. |
| `mealsPerDay` | 2-6 | Plus snacks. |
| `shake` | true \| false | Post-workout shake counted in protein totals. |

`targets` holds the daily `calories`, `proteinG`, `carbsG`, `fatG` (and sometimes `fibreG`) the user saved. It is absent when numbers are withheld. Prefer fresh numbers from `targets.py --app-profile` for planning; if they differ from the saved ones, say so and offer to update them with `update_profile`.

The app also stores fields the web app uses (`preferredStore`, `pantryTracking`, `pantry`). Leave them alone.

## Example `save_profile` call

```json
{
  "firstName": "Alex",
  "profile": {
    "goal": "recomp", "sex": "f", "age": 38, "heightCm": 168, "weightKg": 72, "units": "metric",
    "experience": "new", "trainingDaysPerWeek": 3, "minutesPerSession": 45,
    "equipment": "home_dumbbells", "equipmentNotes": "adjustable dumbbells to 20 kg, bench",
    "injuries": [], "workPattern": "desk", "goalNotes": "get stronger, more energy in the afternoon",
    "familyHistory": ["type 2 diabetes"], "riskFactors": [], "safetyFlags": [], "nutritionMode": "numbers",
    "dietaryPattern": "omnivore", "exclusions": ["pork"], "allergies": [], "cuisines": ["thai", "mediterranean"],
    "eatingWindow": "off", "mealPrep": "batch", "batchDay": "sunday", "mealsPerDay": 3, "shake": true
  },
  "targets": { "calories": 1740, "proteinG": 115, "carbsG": 184, "fatG": 58 }
}
```

The full field definitions and the shared safety rules are in the repository's `contract/` folder (`profile.schema.json`).
