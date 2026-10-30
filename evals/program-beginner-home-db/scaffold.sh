#!/usr/bin/env bash
# Seeds a project-local profile (./.metabolift/ is checked before ~/.metabolift/).
set -euo pipefail
mkdir -p .metabolift
cat > .metabolift/profile.md <<'EOF'
---
schema_version: 1
name:
age: 34
sex: female
height_cm: 165
weight_kg: 63
units: metric
country:
experience: beginner
days_per_week: 3
minutes_per_session: 45
equipment: home_dumbbells
equipment_notes: adjustable dumbbells to 20 kg, flat bench
injuries: [left knee: deep lunges hurt]
activity_level:
work_pattern: desk
goal: recomp
goal_notes:
family_history: [type 2 diabetes]
risk_factors: []
safety_flags: []
nutrition_mode: numbers
dietary_pattern: omnivore
exclusions: [pork]
allergies: []
cuisines: []
eating_window: off
meal_prep: batch
batch_day: sunday
meals_per_day: 3
shake: true
created: 2026-01-01
updated: 2026-01-01
---

## Notes
Seed profile for evals.
EOF
