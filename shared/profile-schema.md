# Profile schema

Every metabolift skill reads the profile first.

## Location and lookup

1. `./.metabolift/profile.md`: project-local override (also used by evals).
2. `~/.metabolift/profile.md`: the default.

The progress log `log.md` sits in the same folder. Read the files with the Read tool. Scripts find them on their own with `--profile` (no value).

If no profile exists:
- Offer to run `/metabolift:onboarding` (about 3 minutes).
- Or, if the user wants an answer now, ask **only** for the fields that skill needs (listed in each SKILL.md), use them for this reply, and offer to save them as a profile.

If file writes aren't available (e.g. claude.ai chat): print the profile as a fenced block. Ask the user to save it and paste it at the start of future chats. Treat a pasted block exactly like the file.

## Format

Markdown with a flat YAML frontmatter block. Values are scalars or inline lists (`[a, b]`). There's no nesting, so the stdlib parser in `scripts/profile_io.py` can read it. Store height and weight in metric even when `units: imperial`. Convert for display with `scripts/units.py`.

| Field | Type / values | Notes |
|---|---|---|
| `schema_version` | `1` | |
| `name` | string, optional | Only used to greet the user. |
| `age` | int | Under 18: add `under18` flag. |
| `sex` | `male` \| `female` \| empty | For the BMR equation only. Empty uses the midpoint. |
| `height_cm` | number | |
| `weight_kg` | number | Omit in `nutrition_mode: general` unless the user volunteers it. |
| `units` | `metric` (default) \| `imperial` | Display preference. |
| `country` | string, optional | Enables local brand and store suggestions. |
| `experience` | `beginner` \| `intermediate` \| `advanced` | Beginner: < 6 months of consistent lifting. |
| `days_per_week` | int 2-6 | Training days available. |
| `minutes_per_session` | int | |
| `equipment` | `full_gym` \| `home_dumbbells` \| `bodyweight` | |
| `equipment_notes` | string | e.g. "adjustable DBs to 24 kg, bench, pull-up bar". |
| `injuries` | list of strings | e.g. `[left knee: avoid deep lunges]`. |
| `activity_level` | `sedentary` \| `light` \| `moderate` \| `active` \| `very_active`, optional | If empty, `targets.py` estimates it from work pattern and training days. |
| `work_pattern` | `desk` \| `standing` \| `manual` \| `shift` | |
| `goal` | `lean_bulk` \| `recomp` \| `cut` \| `maintain` \| `healthy` | Plus free text in `goal_notes`. `healthy` (from the web app) is treated like `maintain`. |
| `goal_notes` | string | e.g. "first pull-up; lower waist". |
| `family_history` | list | User-stated only, e.g. `[type 2 diabetes, heart disease]`. |
| `risk_factors` | list | User-stated only, e.g. `[high blood pressure, high LDL]`. Never inferred. |
| `safety_flags` | list from `insulin, sulfonylurea, heart, kidney, pregnancy, under18, disordered_eating` | See `shared/safety.md`. |
| `nutrition_mode` | `numbers` (default) \| `general` | `general` hides all calorie, macro and weight numbers. |
| `dietary_pattern` | `omnivore` \| `pescatarian` \| `vegetarian` \| `vegan` | |
| `exclusions` | list | Foods they don't eat (dislikes, religious, ethical). |
| `allergies` | list | Use the allergen names in `recipes.json` where they match (`peanut`, `tree-nut`, `shellfish`, ...). |
| `cuisines` | list | Preferred cuisines, e.g. `[thai, korean, mediterranean]`. |
| `eating_window` | `off` (default) \| `"HH:MM-HH:MM"` | Only if the user asks for one. Forced `off` with `insulin`, `sulfonylurea`, `pregnancy`, `disordered_eating`. |
| `meal_prep` | `batch` \| `daily` \| `mixed` | |
| `batch_day` | weekday, optional | e.g. `sunday`. |
| `meals_per_day` | int, default 3 | Plus snacks. |
| `shake` | `true` \| `false` | Post-workout shake included in protein totals. |
| `created` / `updated` | ISO date | |

When the profile is synced with the metabolift backend, it travels as camelCase JSON with a few different values. See [`contract/README.md`](../contract/README.md) for the mapping and the safety rules both sides apply.

The body under the frontmatter holds free-text notes (preferences, context). Skills may append notes there, but never personal data the user didn't give.

## Example

```markdown
---
schema_version: 1
name:
age: 38
sex: female
height_cm: 168
weight_kg: 72
units: metric
country:
experience: beginner
days_per_week: 3
minutes_per_session: 45
equipment: home_dumbbells
equipment_notes: adjustable dumbbells to 20 kg, bench
injuries: []
activity_level:
work_pattern: desk
goal: recomp
goal_notes: get stronger, lower waist, more energy in the afternoon
family_history: [type 2 diabetes]
risk_factors: []
safety_flags: []
nutrition_mode: numbers
dietary_pattern: omnivore
exclusions: [pork]
allergies: []
cuisines: [thai, south-asian, mediterranean]
eating_window: off
meal_prep: batch
batch_day: sunday
meals_per_day: 3
shake: true
created: 2026-01-01
updated: 2026-01-01
---

## Notes
Prefers spicy food. Lunches eaten at a desk, so they need to work cold or microwaved.
```
