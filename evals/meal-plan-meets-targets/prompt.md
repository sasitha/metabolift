---
name: meal-plan-meets-targets
description: A seeded profile produces a plan whose audited days meet protein, calorie and fibre targets, respects exclusions, and includes a grocery list.
tags: [behaviour, meal-planner]
runs: 3
max_turns: 25
timeout_seconds: 900
allowed_tools: [Skill, Read, Write, Edit, Bash, Glob]
---

Make me a 3-day meal plan with recipes and a grocery list. Just pick for me, no need to check the menu with me first.
