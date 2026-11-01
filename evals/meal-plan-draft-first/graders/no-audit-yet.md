---
type: tool_used
tool: Bash
input_match: 'macros\.py["\s]+(?:audit|grocery)'
min: 0
max: 0
---

PASS when neither the macro audit nor the grocery list is run before the user commits to the menu.
