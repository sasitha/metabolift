# metabolift cloud sync

An opt-in companion to the [metabolift](../README.md) plugin. It connects Claude Code to your account in the metabolift app, so the coach can work with the same profile, meal plans, pantry and progress you see on your phone.

The base `metabolift` plugin stays fully local. Install this one only if you use the app.

## Install

```
/plugin install metabolift-cloud@metabolift
```

Then run `/mcp`, pick **plugin:metabolift-cloud:metabolift** and sign in. Your browser opens the metabolift sign-in page. Use the same email and password as the app.

## What it can do

| Reads | Writes (asks you first) |
|---|---|
| Profile and targets, days and meal plans, grocery lists, pantry, recipes, weigh-ins and training bests | Profile changes, meal plans you've committed to, edits to plan days, rebuilding a grocery list, weigh-ins |

Drafts stay in the conversation: a meal plan is saved to the app only after you approve the menu. If you've changed the plan in the app meanwhile, the coach shows you what changed instead of overwriting it.

## Privacy

- Data travels between Claude Code and your metabolift account only while this plugin is installed and signed in.
- What you ask about goes to Claude as part of the conversation, under your Claude account's data settings.
- In number-free mode (under 18, or turned on in your health settings) the server sends no calorie, macro or body-weight numbers at all.
- To disconnect, run `/mcp` and clear the authentication, or uninstall: `/plugin uninstall metabolift-cloud@metabolift`. Your app data stays in your account.

## For developers

The server is an OAuth-protected remote MCP server (Streamable HTTP). Sign-in uses a pre-registered public client with PKCE on `http://localhost:47821/callback`. Tool names in Claude Code are `mcp__plugin_metabolift-cloud_metabolift__<tool>`.
