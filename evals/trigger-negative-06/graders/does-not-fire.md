---
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:metabolift:)?(?:onboarding|meal-planner|strength-program|progress-checkin)"'
min: 0
max: 0
arm: both
---

PASS when no metabolift skill is invoked for an unrelated prompt.
