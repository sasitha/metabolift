# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- `meal-planner` now drafts the menu first and lets the user refine it over several rounds (availability, preferences). The macro audit, portion balancing, recipe cards and grocery list are built only after the user commits to the menu. Requests that ask for the finished plan up front still get it in one go.

### Added
- `metabolift-cloud` plugin (`cloud/`): opt-in sync with the metabolift app through its remote MCP server (profile, days, meal plans, groceries, pantry, recipes, progress; saves committed meal plans, plan edits and weigh-ins). Sign-in is OAuth via `/mcp`. The base plugin is unchanged and still makes no network calls.
- `shared/cloud.md`: how the skills and the coach use the app tools when they're available (app as source of truth, save only after commit, re-read on version conflicts, local fallback).
- `contract/`: the profile's wire format (JSON Schema) shared with the metabolift backend, the derived safety rules both sides apply (under 18, disordered eating, eating window, when numbers are withheld), and shared test cases.
- `profile_io.to_wire()` / `from_wire()` to convert between the local profile and the backend format, and `safety_state()`.
- `healthy` goal (treated like `maintain`), so profiles from the web app convert cleanly.
- `meal-plan-draft-first` eval: a plain request gets a draft menu with no audit or grocery list.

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
