# Profile template

Fill every field; leave unknown optional fields empty (`key:`). Keep the frontmatter flat (scalars or `[a, b]` lists only). See `shared/profile-schema.md` for allowed values.

```markdown
---
schema_version: 1
name:
age:
sex:
height_cm:
weight_kg:
units: metric
country:
experience: beginner
days_per_week: 3
minutes_per_session: 45
equipment: bodyweight
equipment_notes:
injuries: []
activity_level:
work_pattern: desk
goal: recomp
goal_notes:
family_history: []
risk_factors: []
safety_flags: []
nutrition_mode: numbers
dietary_pattern: omnivore
exclusions: []
allergies: []
cuisines: []
eating_window: off
meal_prep: daily
batch_day:
meals_per_day: 3
shake: false
created: YYYY-MM-DD
updated: YYYY-MM-DD
---

## Notes
<!-- Free-text context the user shared: schedule, preferences, what has or hasn't worked before. -->
```

## No-write environments

When you can't write files, print the filled block above inside one fenced code block, then say:

> Save this as `profile.md` (or keep it in a note). Next time, paste it at the start of the chat and I'll pick up where we left off. In Claude Code it lives at `~/.metabolift/profile.md`.
