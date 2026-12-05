<!-- Generated from shared/connect.md by tools/build_skills.py. Edit the source, not this copy. -->
# Connect to metabolift (step 0 of every metabolift skill)

metabolift keeps the user's profile, meal plans, workouts and progress in their metabolift account. The plugin works only when that account is connected. Do this before anything else.

## 1. Check the connection
Call `get_profile`. In Claude Code its full name is `mcp__plugin_metabolift_metabolift__get_profile`.

- **No metabolift tools available, or the call says authentication is needed:** the account isn't connected. Explain how to connect, in one short message, and stop. Don't plan anything from memory or guesses.
  - **Claude app or claude.ai (chat, Cowork):** Customize → Plugins → metabolift → Connectors → **Connect**, then sign in.
  - **Claude Code:** run `/mcp`, pick **plugin:metabolift:metabolift**, choose **Authenticate**, then sign in.
  - **No account yet:** sign up in the metabolift app first (https://app.staging.metabolift.sasitha.dev, the preview service), then connect.
  - Sign-in opens the metabolift login page, then an "Allow access?" page. Tell the user to come back and repeat their request afterwards.
- **"Profile not found":** they're connected but haven't set up a profile. Run the onboarding skill, which saves the profile with `save_profile`.
- **A profile came back:** use it for the whole conversation. Don't ask for anything it already contains.

## 2. Use the profile
- Fields are camelCase. They're listed in `profile-schema.md`.
- **`numbersWithheld: true`** (under 18, or number-free mode): show no calories, macros, portion weights, body weight, waist or lab values, and don't ask for them. The tool results already leave them out.
- **To run the calculators,** save the `get_profile` result as JSON to `/tmp/metabolift/profile.json` and pass it with `--app-profile`. The same goes for plans (`plan.json`) and progress (`progress.json`). These are scratch files; the app is the record.

## 3. Saving
- Write to the app only what the user asked for or agreed to: a committed meal plan, an agreed program, a weigh-in or check-in they gave you, a profile change they asked for.
- **Version conflict:** the app changed first. Re-read, show the user what changed, and ask before writing again.
- **Errors:** if a tool call fails, say what failed in one line. Don't retry in a loop or invent results.
