# Prompts

Reusable prompts for this build. Paste a prompt into Claude Code (or another coding agent) and
fill the `{{...}}` slots. Each prompt uses the same shape: role, context in XML tags, numbered
steps with a check for each step, rules, and an exact output format.

| Prompt | Use it to |
|---|---|
| `build-lesson.md` | Build one lesson from `docs/PLAN.md` on its own branch |
| `write-explainer.md` | Write the `<file>.md` explainer for one code or config file |
| `review-lesson.md` | Review a lesson pull request before the merge |
| `sessions/` | The brief for each work session, with its date |

## Why saved prompts

| Reason | Effect |
|---|---|
| The same task gets the same instructions | The output has the same quality each time |
| The rules are written once | You do not forget a rule in a hurry |
| You can read the prompt to learn | A prompt is a short spec of how the work is done |
