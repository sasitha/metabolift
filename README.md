<p align="center"><img src=".claude-plugin/icon.png" width="96" alt="metabolift icon"></p>

<h1 align="center">metabolift</h1>

<p align="center"><b>A Claude Code plugin that coaches strength training and nutrition, with every recommendation blood-sugar-aware and heart-healthy.</b></p>

<p align="center">
  <a href="https://github.com/<GITHUB_USER>/metabolift/actions/workflows/ci.yml"><img src="https://github.com/<GITHUB_USER>/metabolift/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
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

metabolift builds those defaults into every meal plan, program and check-in. It personalises them from a profile you create once. It is careful in the cases that need care: glucose-lowering medication, heart symptoms, kidney disease, pregnancy, under-18s, and a history of disordered eating.

## Install

In Claude Code:

```
/plugin marketplace add <GITHUB_USER>/metabolift
/plugin install metabolift@metabolift
```

Or from a shell:

```bash
claude plugin marketplace add <GITHUB_USER>/metabolift
```

```bash
claude plugin install metabolift@metabolift
```

The scripts need Python 3.10+ with no extra packages. Without Python, the skills fall back to showing their formulas.

**Using the metabolift app?** Add the optional cloud plugin so the coach works with your app profile, meal plans, pantry and progress. Then run `/mcp` to sign in. See [cloud/README.md](cloud/README.md).

```
/plugin install metabolift-cloud@metabolift
```

## Quick start

```
/metabolift:onboarding
```

A short interview (four small batches of questions, with a health screen) creates your profile at `~/.metabolift/profile.md` and calculates your targets. Then:

| Command | What you get |
|---|---|
| `/metabolift:meal-planner` | A draft menu you refine until it's right, then the daily macro audit, recipe cards and grocery list |
| `/metabolift:strength-program` | Weekly table and session cards with swaps, progression, deloads, cardio and desk snacks |
| `/metabolift:progress-checkin` | Logged check-in, 2-3 week trends and small, explained adjustments |
| `@agent-metabolift:coach` | One request across all of the above, e.g. "set me up for the next 4 weeks" |

You don't have to use slash commands. The skills also trigger from plain requests:

- "Make me a 5-day high-protein meal plan I can batch cook on Sunday, Thai and Korean flavours."
- "I've got dumbbells at home and 3 days a week. Write me a program that's kind to my bad knee."
- "Weekly check-in: 81.2 kg, waist 88 cm, goblet squat 22x10, slept about 6 hours, work is mad."
- "Just give me the grocery list for next week."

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
Lift goblet squat: best 29.3, latest 28.6, 2 session(s) since best (STALLED)
fasting_glucose_mmol: 5.8 (above reference 3.9-5.5 mmol/L) Outside the standard reference range: discuss with your doctor.
Averages: sleep 6.3 h, stress 4.0/5 | sleep below 7 h | stress high
```

The skill turns that into "sleep first, don't add volume this week, change the squat's rep scheme, and talk to your doctor about that glucose reading". The calorie cut waits until recovery improves. There are longer samples in [docs/examples.md](docs/examples.md).

## How it works

```mermaid
flowchart LR
    U([You]) -->|/metabolift:onboarding| ON[onboarding skill]
    ON -->|interview + safety screen| P[(~/.metabolift/profile.md)]
    U -->|plan / program / check-in| C{{coach agent<br/>optional router}}
    C --> MP[meal-planner]
    C --> SP[strength-program]
    C --> PC[progress-checkin]
    P --> MP & SP & PC
    MP -->|plan.json| MAC[macros.py<br/>audit + grocery]
    MP & ON --> TGT[targets.py<br/>BMR, TDEE, protein, fibre]
    PC --> CHK[checkin.py<br/>trends + stalls]
    CHK <--> L[(~/.metabolift/log.md)]
    TGT & MAC & CHK --> SAFE[[safety guards<br/>under 18, ED mode, meds, kidney]]
    REF[references/ + shared/<br/>framework, recipes, rules, sources] -.-> MP & SP & PC
```

**Design choices:**
- **The model doesn't do the arithmetic.** Calorie targets, macro sums, grocery quantities and trend slopes come from small, tested Python scripts (stdlib only). The model plans and explains; the scripts calculate.
- **Safety in two layers.** Skills follow [`shared/safety.md`](shared/safety.md), and the scripts also refuse to produce numbers when they shouldn't. For example, `targets.py` exits with code 3 for under-18s or in disordered-eating mode.
- **Lean context.** All four skills plus the agent add about 500 tokens to a session (`claude plugin details metabolift`). Detail lives in `references/` and loads only when a skill runs.
- **Portable skills.** Frontmatter uses only fields that claude.ai skill uploads accept. Without file writes, onboarding prints a profile block you paste back next time.

More in [docs/architecture.md](docs/architecture.md).

## Privacy

Your data stays in your own files: `~/.metabolift/profile.md`, `log.md` and saved plans. The `metabolift` plugin has no server, no telemetry, no MCP connections and no network calls. Data goes to the metabolift app only if you install the separate, opt-in `metabolift-cloud` plugin and sign in. That plugin reads your app data and saves only what you approve, such as committed meal plans and weigh-ins. Number-free profiles get no calorie, macro or weight numbers from the server at all. Delete `~/.metabolift/` to remove everything. A project-local `./.metabolift/` overrides the home folder and is git-ignored in this repo. Conversations with Claude are covered by your Claude account's own data settings.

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

Evals use [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals): 50 trigger cases plus 6 behaviour and safety cases. Running them costs model usage. See [docs/testing.md](docs/testing.md) for the commands, and [CONTRIBUTING.md](CONTRIBUTING.md) for how to add recipes, cases or skills.

## Roadmap

- MCP server to import wearable and CGM data (steps, sleep, glucose) into check-ins
- More cuisines and recipes (West African, Caribbean, Persian, Filipino), plus a recipe-contribution guide
- Progress charts rendered from `log.md`
- Cycle-aware check-in notes and menopause-specific guidance
- Translations

## License

[MIT](LICENSE)
