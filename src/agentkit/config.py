"""Settings for the whole repo, read once from the environment and `.env`.

Owns: every setting name and its default value.
Does not own: API keys (the provider SDKs read them from the environment themselves).
"""

import os

from dotenv import load_dotenv

# override=False: a variable set in the shell wins over the same name in .env.
load_dotenv(override=False)

DEFAULT_MODEL = "ollama:llama3.1:8b"
LLM_MODEL = os.getenv("LLM_MODEL", DEFAULT_MODEL)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Agent brake: the most model calls in one run. Each call costs time and money.
MAX_MODEL_CALLS = 12
