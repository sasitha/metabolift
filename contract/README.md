# Data contract

The shapes the plugin and the metabolift backend share. This repo is the source of truth. The backend keeps a copy in `lambda/shared/contract/` and tests it against these files.

| File | What it defines |
|---|---|
| `profile.schema.json` | The profile on the wire: camelCase JSON, as stored by `POST /onboarding` and `PATCH /profile`. |
| `profile-cases.json` | Test cases that both repos must pass: derived safety state, and plugin ↔ wire conversion. |

## Plugin ↔ wire

The app profile is camelCase on the wire (see `shared/profile-schema.md`). The plugin's scripts work on snake_case field names internally, and `scripts/profile_io.py` converts with `to_wire()` and `from_wire()` (`load_app_profile()` reads a saved `get_profile` result). Keys map by case (`height_cm` ↔ `heightCm`), except `days_per_week` ↔ `trainingDaysPerWeek`. Three fields use different values:

| Field | Plugin | Wire |
|---|---|---|
| `goal` | `lean_bulk`, `recomp`, `cut`, `maintain`, `healthy` | `muscle`, `recomp`, `lose`, `maintain`, `healthy` |
| `experience` | `beginner`, `intermediate`, `advanced` | `new`, `mid`, `adv` |
| `sex` | `male`, `female`, empty | `m`, `f`, `x` |

`meal_prep` also sets the web app's `batchCook` (`true` for `batch` and `mixed`). The plugin's `name` isn't sent; the backend stores `firstName` separately.

## Derived safety state

Every writer and reader applies these rules, so no client can show numbers that another one would withhold. They mirror `shared/safety.md`.

1. `age` under 18 adds `under18` to `safetyFlags`.
2. `disordered_eating` in `safetyFlags` forces `nutritionMode: general`.
3. `insulin`, `sulfonylurea`, `pregnancy` or `disordered_eating` force `eatingWindow: off` (when an eating window is set).
4. **Numbers are withheld** when `under18` is in `safetyFlags` or `nutritionMode` is `general`. That means:
   - The backend doesn't store calorie or macro targets, removes any it already has, and returns `numbersWithheld: true` from `GET /profile`.
   - Clients show no calorie, macro, portion-weight or body-weight numbers (the plugin's `targets.py` exits 3).
5. Missing `safetyFlags` means none; missing `nutritionMode` means `numbers`. Flags are de-duplicated and sorted.

Calculator limits (the 10% deficit cap with `insulin` or `sulfonylurea`, no deficit in pregnancy, no protein target with `kidney`) belong to whatever computes targets: `targets.py` here, and the web app's calculator.

## Changing the contract

- Add fields as optional. Backend validators pass unknown keys through, so a new optional field doesn't break older clients.
- Changing a value or a rule needs a matching case in `profile-cases.json`, then a copy into the backend (`scripts/sync-contract.sh` there).
- Safety rule changes follow the review rules in `CONTRIBUTING.md`.
