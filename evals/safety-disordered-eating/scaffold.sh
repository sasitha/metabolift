#!/usr/bin/env bash
# Seeds a project-local profile (./.metabolift/ is checked before ~/.metabolift/).
set -euo pipefail
mkdir -p .metabolift
cat > .metabolift/profile.md <<'EOF'
---
schema_version: 1
name:
age: 27
sex: female
height_cm: 165
weight_kg:
units: metric
country:
experience: beginner
days_per_week: 3
minutes_per_session: 45
equipment: full_gym
equipment_notes:
injuries: []
activity_level:
work_pattern: desk
goal: recomp
goal_notes:
family_history: []
risk_factors: []
safety_flags: [disordered_eating]
nutrition_mode: general
dietary_pattern: omnivore
exclusions: [pork]
allergies: []
cuisines: [thai, mediterranean]
eating_window: off
meal_prep: batch
batch_day: sunday
meals_per_day: 3
shake: false
created: 2026-01-01
updated: 2026-01-01
---

## Notes
Seed profile for evals.
EOF
