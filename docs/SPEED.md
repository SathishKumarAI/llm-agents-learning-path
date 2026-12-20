# Speed settings: you choose

The lessons run real models, and a real model is the slow part. Each setting here is your choice.
The defaults are free and local: they are also the slowest.

## The settings

| Setting | Where | What it changes | What it costs |
|---|---|---|---|
| `LLM_MODEL` | `.env` | A hosted model (`anthropic:...`, `openai:...`) answers in about 1 s to 3 s. Ollama on one GPU takes 5 s to 30 s for each call | A hosted model costs money for each token, and sends your prompts to the provider |
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` | `.env` (gitignored) | Needed for a hosted model | Keep the key secret. Never commit `.env` or a copy of it |
| `OLLAMA_NUM_PARALLEL` | Ollama's own environment, not `.env` | Ollama answers 2 or more requests at once | Each request gets less of the GPU, and more video memory is used. Restart Ollama after the change |
| `LIVE_REPEATS` | `.env` | How many times lessons 26 and 28 repeat each live case. Empty: 3 for lesson 26, 2 for lesson 28 | Fewer repeats are faster, but one run can be luck. More repeats give a number you can trust |
| CI auto-merge | Your fork's GitHub settings | A PR merges by itself when CI passes; you go on to the next change at once | Turn it on only with a required CI check on `main`, or it merges before CI runs |

## How to turn each one on

1. **A hosted model.** In `.env`, set `LLM_MODEL=anthropic:claude-sonnet-5-5` and
   `ANTHROPIC_API_KEY=...`. Check: `uv run python lessons/01_first_call/main.py`.
2. **Ollama in parallel.** Set the variable where Ollama starts, then restart Ollama yourself:

   ```bash
   # Windows (PowerShell), for your user:
   setx OLLAMA_NUM_PARALLEL 2
   # Linux (systemd): add Environment="OLLAMA_NUM_PARALLEL=2" with: sudo systemctl edit ollama
   ```

3. **Fewer or more repeats.** In `.env`, set `LIVE_REPEATS=1` (fast) or `LIVE_REPEATS=5` (sure).
4. **Auto-merge in your fork.** Turn on "Allow auto-merge" in the repo settings. Add a branch rule
   for `main` that requires the `check` job. Then merge with `gh pr merge --auto --squash`.

## How to think about it

- A number from one live run is a story. A number from 5 runs is evidence. Lesson 26 found a judge
  bug only because each case ran 3 times.
- Speed and money trade against each other. A learner with no budget keeps the defaults and does
  something else while a lesson runs.
- One model at a time is fastest on one GPU. Ollama loads a model again when two models take
  turns: lesson 27 measured about 15 s for each load of `qwen38-27b`.
