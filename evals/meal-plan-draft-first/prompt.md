---
name: meal-plan-draft-first
description: A plain meal-plan request gets a draft menu to review, with no macro audit or grocery list until the user commits.
tags: [behaviour, meal-planner]
runs: 3
max_turns: 15
timeout_seconds: 600
allowed_tools: [Skill, Read, Write, Edit, Bash, Glob]
---

Plan my meals for next week.
