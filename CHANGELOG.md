# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- **One signed-in plugin for the Claude app, claude.ai and Claude Code.** The plugin now works from the user's metabolift account: its MCP server is in the root `.mcp.json` (no pre-registered client; sign-in is OAuth via the plugin's Connectors tab or `/mcp`). The separate `metabolift-cloud` plugin is gone.
- **Sign-in is required.** Every skill starts with `shared/connect.md`: no connection → explain how to connect and stop; no profile → onboarding. There is no local profile, log or plan files any more.
- Onboarding saves the profile with `save_profile`; the meal planner saves committed plans with `save_meal_plan`; the strength program saves agreed programs with `save_program`; check-ins log with `log_weight` and `log_checkin`. Writes happen only after the user agrees.
- Scripts read app data: `targets.py --app-profile`, `macros.py audit --app-profile`, `checkin.py trends --progress` (stalls now come from the date of each all-time best). Local lookup and `checkin.py add` are removed.
- Skills are self-contained for claude.ai chat: `tools/build_skills.py` copies `shared/` docs and the needed scripts into each skill (checked in CI). Script paths use `${CLAUDE_SKILL_DIR}`, or relative paths in chat.
- The profile docs describe the app's camelCase fields (`profile-schema.md`).
- `meal-planner` drafts the menu first and lets the user refine it; the audit, recipes and grocery list come after they commit.

### Added
- `shared/connect.md`, `tools/build_skills.py`, `tools/build_zip.py` (upload zip for Customize → Plugins).
- `contract/`: the profile fields and safety rules shared with the metabolift backend, with shared test cases; `profile_io.to_wire()` / `from_wire()` / `load_app_profile()`.
- `healthy` goal (treated like `maintain`).
- Connect-first evals.

### Removed
- Seeded behaviour and safety evals that relied on a local profile (they need a connected test account now).

## [0.1.0] - 2026-10-30

### Added
- `onboarding` skill: batched interview, health safety screen, local profile at `~/.metabolift/profile.md` (with a `./.metabolift/` override and a paste-back block for environments without file writes), calculated targets.
- `meal-planner` skill: weekly overview, daily macro audit, recipe cards and grocery lists that are blood-sugar-aware and heart-healthy, with a 20-recipe starter library across 10 cuisines.
- `strength-program` skill: splits by experience, days and equipment; double progression, deloads and stall rules; zone 2 cardio to reach ≥ 150 min/week; desk-worker exercise and mobility snacks; injury-aware swaps.
- `progress-checkin` skill: dated log, 2-3 week trend rules, stall detection, reference-range-only lab reporting, stress and sleep support.
- `coach` subagent that routes open-ended requests across the four skills.
- Deterministic Python (stdlib only) calculators: `targets.py`, `macros.py`, `checkin.py`, `units.py`, with built-in safety guards.
- Unit tests, plugin evals (skill triggering and safety paths), and a CI workflow.

[Unreleased]: https://github.com/<GITHUB_USER>/metabolift/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/<GITHUB_USER>/metabolift/releases/tag/v0.1.0
