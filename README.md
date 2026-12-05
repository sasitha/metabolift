<p align="center"><img src=".claude-plugin/icon.png" width="96" alt="metabolift icon"></p>

<h1 align="center">metabolift</h1>

<p align="center"><b>A Claude plugin (Claude app, claude.ai and Claude Code) that coaches strength training and nutrition, with every recommendation blood-sugar-aware and heart-healthy.</b></p>

<p align="center">
  <a href="https://github.com/sasitha/metabolift/actions/workflows/ci.yml"><img src="https://github.com/sasitha/metabolift/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/version-0.1.0-blue.svg" alt="version 0.1.0">
  <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-informational.svg" alt="Python 3.10+, stdlib only">
</p>

---

## Why this exists

Most fitness tools optimise for "gains". Many people with desk jobs want to get stronger **and** lower their risk of type 2 diabetes and heart disease, especially when it runs in the family. Those goals mostly agree, but the details matter:
- low-GI carbs paired with protein and fibre
- oily fish and olive oil over saturated fat
- walking after meals
- breaking up long sitting
- 150+ minutes of cardio alongside lifting

metabolift builds those defaults into every meal plan, program and check-in. It personalises them from the profile in your metabolift account, and saves your plans back there. It is careful in the cases that need care: glucose-lowering medication, heart symptoms, kidney disease, pregnancy, under-18s, and a history of disordered eating.

## What is metabolift?

metabolift is a web app for meal planning, groceries and pantry, strength training and progress check-ins, shared with your household where that helps. This plugin lets Claude work with your metabolift account: it reads your profile, then plans with you and saves what you agree to back to the app.

> **Preview.** The plugin currently connects to the metabolift **preview** service at [app.staging.metabolift.sasitha.dev](https://app.staging.metabolift.sasitha.dev). Preview data may be reset without notice, so don't rely on it as your only record. The plugin will move to the production service when it launches.

## Install

metabolift works in the Claude app (chat and Cowork), on claude.ai and in Claude Code. You need a metabolift account: [sign up here](https://app.staging.metabolift.sasitha.dev) first.

**Claude app or claude.ai:** download `metabolift.zip` from the [latest release](https://github.com/sasitha/metabolift/releases), then Customize → Plugins → Add → **Upload plugin** and choose the zip. If your app offers **Add marketplace**, you can enter `sasitha/metabolift` there instead.

**Claude Code:**

```
/plugin marketplace add sasitha/metabolift
/plugin install metabolift@metabolift
```

## Connect your account

The plugin works from your metabolift account, so connect it once:

- **Claude app / claude.ai:** Customize → Plugins → metabolift → **Connectors** → **Connect**.
- **Claude Code:** run `/mcp`, pick **plugin:metabolift:metabolift**, then **Authenticate**.

Your browser opens the metabolift sign-in page, then asks you to allow access. No account yet? [Sign up in the metabolift app](https://app.staging.metabolift.sasitha.dev) first. If you ask for something before connecting, the plugin tells you how.

## Quick start

> Set me up with metabolift.

New accounts get a short interview (four small batches of questions, with a health screen). It calculates your targets and saves your profile to the app. From then on, every metabolift skill starts from that profile. Then:

| Command | What you get |
|---|---|
| `/metabolift:meal-planner` | A draft menu you refine until it's right, then the daily macro audit, recipe cards and grocery list, with the plan saved to your app |
| `/metabolift:strength-program` | Weekly table and session cards with swaps, progression, deloads, cardio and desk snacks, saved as your program in the app |
| `/metabolift:progress-checkin` | Check-in logged to the app, 2-3 week trends and small, explained adjustments |
| `@agent-metabolift:coach` | One request across all of the above, e.g. "set me up for the next 4 weeks" (Claude Code and Cowork) |

You don't have to use slash commands. The skills also trigger from plain requests:

- "Make me a 5-day high-protein meal plan I can batch cook on Sunday, Thai and Korean flavours."
- "I've got dumbbells at home and 3 days a week. Write me a program that's kind to my bad knee."
- "Weekly check-in: 81.2 kg, waist 88 cm, slept about 6 hours, work is mad."
- "Just give me the grocery list for this week's plan."

## Example output

**Daily macro audit** (from `macros.py audit`). The planner first shows a draft menu and lets you swap dishes for what's available or what you fancy. Once you commit to the menu, it runs the audit and adjusts portions and snacks until every day is within target.

First draft:

| Day | Protein (g) | Carbs (g) | Fat (g) | Fibre (g) | kcal | Flags |
|---|---|---|---|---|---|---|
| Mon | 110 | 160 | 50 | 28 | 1476 | kcal 1476 < 1640 |
| Tue | 136 | 167 | 54 | 30 | 1641 | ok |
| Wed | 122 | 187 | 46 | 31 | 1591 | kcal 1591 < 1640 |

After adding a post-workout shake on Monday and edamame on Wednesday:

| Day | Protein (g) | Carbs (g) | Fat (g) | Fibre (g) | kcal | Flags |
|---|---|---|---|---|---|---|
| Mon | 143 | 184 | 56 | 31 | 1748 | ok |
| Tue | 136 | 167 | 54 | 30 | 1641 | ok |
| Wed | 140 | 201 | 58 | 39 | 1815 | ok |
| **Weekly avg** | **140** | **184** | **56** | **33** | **1735** | ok |

**Weekly overview**

| Day | Breakfast | Lunch | Dinner | Snacks/Shake |
|---|---|---|---|---|
| Mon | Protein overnight oats (B) | Thai holy basil chicken + brown rice (B) | Miso salmon traybake | Shake, edamame |
| Tue | Protein overnight oats (B) | Thai holy basil chicken (L) | Chickpea shakshuka | Shake |
| Wed | Protein overnight oats (B) | Lemon-herb chicken quinoa salad (B) | Spinach dal tadka | Yogurt-walnut pot, edamame |

**Program week** (beginner, home dumbbells, desk job)

| Day | Session | Cardio | Desk snacks |
|---|---|---|---|
| Mon | Full body A: goblet squat, DB floor press, one-arm row, DB RDL, suitcase carry | 15 min walk after lunch | sit-to-stands, stairs |
| Tue | - | 40 min zone 2 | calf raises, open books |
| Wed | Full body B: DB hip thrust, seated DB press, band pulldown, step-up, dead bug | 15 min walk after dinner | wall slides |
| Thu | - | 30 min zone 2 | stairs, hip flexor stretch |
| Fri | Full body A | 15 min walk after lunch | desk push-ups |
| Sat | - | 45 min long walk | - |

**Check-in trend** (from `checkin.py trends`)

```
Weight trend: -0.01 kg/week (-0.01% BW/week) over 21 days; goal band -1.0..-0.25%: above_band -> suggest -150 kcal/day
Lift goblet squat: best 24 x 10 on 2026-01-02 (24 days ago, STALLED)
fasting_glucose_mmol: 5.8 (above reference 3.9-5.5 mmol/L) Outside the standard reference range: discuss with your doctor.
Averages: sleep 6.3 h, stress 4.0/5 | sleep below 7 h | stress high
```

The skill turns that into "sleep first, don't add volume this week, change the squat's rep scheme, and talk to your doctor about that glucose reading". The calorie cut waits until recovery improves. There are longer samples in [docs/examples.md](docs/examples.md).

## How it works

```mermaid
flowchart LR
    U([You in Claude]) -->|set me up / plan / program / check-in| SK[metabolift skills<br/>onboarding, meal-planner,<br/>strength-program, progress-checkin]
    SK -->|MCP over OAuth| MCP[metabolift MCP server]
    MCP --> APP[(Your metabolift account<br/>profile, plans, program, check-ins)]
    APP --> WEB([metabolift web app])
    SK --> PY[skill scripts<br/>targets.py, macros.py, checkin.py]
    PY --> SAFE[[safety guards<br/>under 18, number-free mode, meds, kidney]]
    MCP --> SAFE
    REF[references/<br/>framework, recipes, rules, sources] -.-> SK
```

**Design choices:**
- **The model doesn't do the arithmetic.** Calorie targets, macro sums, grocery quantities and trend slopes come from small, tested Python scripts (stdlib only). The model plans and explains; the scripts calculate.
- **Safety in three layers.** Skills follow [`shared/safety.md`](shared/safety.md). The scripts refuse to produce numbers when they shouldn't (`targets.py` exits with code 3 for under-18s or number-free mode). And the server itself sends no calorie, macro, body-weight, waist or lab numbers for those profiles.
- **Your app is the record.** Drafts stay in the conversation; plans, programs and check-ins are saved to your account only after you agree. If you changed something in the app meanwhile, the plugin shows you what changed instead of overwriting it.
- **Lean context.** All four skills plus the agent add about 500 tokens to a session (`claude plugin details metabolift`). Detail lives in `references/` and loads only when a skill runs.
- **Works everywhere.** Each skill folder carries its own references and scripts (generated by `tools/build_skills.py`), because chat runs skills from their own folder. Frontmatter uses only fields claude.ai accepts.

More in [docs/architecture.md](docs/architecture.md).

## Privacy

- **Where your data lives.** Your profile, plans, program and check-ins live in your metabolift account on the metabolift server. The plugin itself stores nothing: calculators work on temporary scratch files in `/tmp/metabolift/` during a conversation.
- **What the plugin sends.** Only what you agree to save: a profile you set up, a committed meal plan, an agreed program, recipes or exercises you ask to keep, and weigh-ins or check-ins you give it. This can include health information you choose to enter, such as medication flags, fasting glucose or HbA1c.
- **Shared with your household (wellness circle).** Meal plans, grocery lists, the pantry and recipes are shared with everyone in your circle, so anything Claude saves there is visible to them. Your profile, training, weights and check-ins stay yours. When planning for a circle, Claude sees each member's first name, portion, diet, allergies, exclusions, cuisines and planning needs such as "steady carbs", but never their body numbers or health details.
- **Sign-in** uses OAuth: Claude never sees your password, and you can disconnect at any time (Connectors in the Claude app, or `/mcp` in Claude Code).
- **Your Claude conversations** are covered by your Claude account's data settings.
- **Number-free mode** (under 18, or turned on in your health settings): the server sends no calorie, macro, body-weight, waist or lab numbers at all.
- **No telemetry.** The plugin's only network connection is to the metabolift server.

A full privacy policy for the metabolift service (retention, deletion and where data is hosted) will be published before launch.

## Safety

metabolift is **educational information, not medical advice**. See [DISCLAIMER.md](DISCLAIMER.md).

- Onboarding screens for glucose-lowering medication (insulin, sulfonylureas), heart disease or symptoms, kidney disease, pregnancy, under-18s and disordered eating. It recommends clinician input and adapts the plan: capped deficits, no fasting windows, no protein targets, or no numbers at all.
- It never diagnoses. Lab values are reported only as in or out of the standard reference range, with "discuss with your doctor".
- Recommendations cite public guidelines (WHO, ADA, AHA, ISSN, ACSM). Sources are in [`shared/sources.md`](shared/sources.md).

## Development

```bash
claude --plugin-dir .
```

```bash
python3 -m unittest discover -s tests -v
```

```bash
claude plugin validate --strict .
```

After editing `shared/` or `scripts/`, run `python3 tools/build_skills.py` to refresh the copies inside each skill.

Evals use [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals): 50 trigger cases plus 3 connect-first cases. Running them costs model usage. See [docs/testing.md](docs/testing.md) for the commands, and [CONTRIBUTING.md](CONTRIBUTING.md) for how to add recipes, cases or skills.

## Roadmap

- MCP server to import wearable and CGM data (steps, sleep, glucose) into check-ins
- More cuisines and recipes (West African, Caribbean, Persian, Filipino), plus a recipe-contribution guide
- Progress charts from your check-in history
- Cycle-aware check-in notes and menopause-specific guidance
- Translations

## License

[MIT](LICENSE)
