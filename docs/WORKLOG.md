# Worklog

## 2026-12-19: repo scaffold

- Made the public repo `SathishKumarAI/llm-agents-learning-path` in `~/coding/now/`.
- Added uv project `agentkit` with LangChain 1.7.0, langchain-core 1.9.5, and the Anthropic,
  OpenAI and Ollama provider packages. Versions are in `uv.lock`.
- Added CI: ruff check, ruff format, pyright, pytest.
- Added the explainer rule: each file `x` has `x.md`. `tests/test_explainers.py` enforces it.
  The test failed first with 8 files listed, then passed after the explainers were written.
- Added `docs/PLAN.md` (35 steps) and `docs/prompts/` (build, explain, review, session brief).
- Not done: lesson code. Removal of the old empty folder, which needs the user's yes.
