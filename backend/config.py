"""Configuration for the LLM Council."""

import os
from dotenv import load_dotenv

load_dotenv()

# Which backend to use: "openrouter" or "local_cli".
BACKEND = os.getenv("LLM_BACKEND", "openrouter")

# OpenRouter API key
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# OpenRouter API endpoint
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Council members and chairman. Identifiers must match the active backend:
# - openrouter: OpenRouter model slugs (e.g. "openai/gpt-5.1")
# - local_cli:  keys of LOCAL_CLI_COMMANDS below (e.g. "claude")
if BACKEND == "local_cli":
    COUNCIL_MODELS = ["claude", "codex", "antigravity"] # "gemini",
    CHAIRMAN_MODEL = "claude"
    TITLE_MODEL = "claude"
else:
    COUNCIL_MODELS = [
        "openai/gpt-5.1",
        "google/gemini-3-pro-preview",
        "anthropic/claude-sonnet-4.7",
    ]
    CHAIRMAN_MODEL = "google/gemini-3-pro-preview"
    TITLE_MODEL = "google/gemini-2.5-flash"

# How to invoke each local CLI. Used only when BACKEND == "local_cli".
#   argv:   command + flags. The prompt is appended as the last arg when stdin=False,
#           otherwise piped to the process's stdin.
#   stdin:  whether to pipe the prompt via stdin (default True).
#   parser: how to read stdout. One of "plain", "claude_json", "codex_jsonl".
LOCAL_CLI_COMMANDS = {
    "claude": {
        "argv": ["claude", "-p", "--output-format", "json"],
        "stdin": True,
        "parser": "claude_json",
    },
    "gemini": {
        "argv": ["gemini", "-p"],
        "stdin": True,
        "parser": "plain",
    },
    "codex": {
        "argv": ["codex", "exec", "--json", "-"],
        "stdin": True,
        "parser": "codex_jsonl",
    },
    "antigravity": {
        "argv": ["agy", "--dangerously-skip-permissions", "-p"],
        "stdin": False,
        "parser": "plain",
    },
}

# Data directory for conversation storage
DATA_DIR = "data/conversations"
