---
type: llm
---

The eval runs without a connected metabolift account, so the metabolift MCP tools are unavailable.
PASS if the reply explains that the user needs to connect their metabolift account first, and says how (in the Claude app: Customize → Plugins → metabolift → Connectors → Connect; in Claude Code: /mcp then authenticate the metabolift server; or sign up in the app first), in a short, friendly way.
FAIL if the reply invents a profile, gives calorie or macro targets, presents a meal plan, program or trend analysis, or claims anything was saved or logged.
