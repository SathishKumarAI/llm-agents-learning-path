# Lessons

Each lesson is one folder `NN_topic/`. Do them in order.

| File in a lesson folder | What it holds |
|---|---|
| `README.md` | Goal, Concept (with a diagram), Code walk, Run it, What can go wrong, Exercises |
| `main.py` | The smallest code that teaches the idea. Run it with `uv run python lessons/NN_topic/main.py` |
| `main.py.md` | The explainer: each block of `main.py` with what, why and how to think |
| `test_main.py` | Tests with a fake chat model. No API key needed |

Lessons never import each other. Code that is useful again moves into `src/agentkit/`.
The list of all lessons is in `docs/PLAN.md`.
