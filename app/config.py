"""Runtime configuration: env-var lookup, defaults, and OpenAI client construction.

Kept separate from the extractor so unit tests can build a fake client without
touching the network or env vars.
"""

from __future__ import annotations

import os
from typing import Final

from openai import OpenAI

from .exceptions import ConfigurationError

DEFAULT_BASE_URL: Final[str] = "https://inference.do-ai.run/v1"
DEFAULT_MODEL: Final[str] = "llama3.3-70b-instruct"
REQUEST_TIMEOUT_S: Final[float] = 30.0
MAX_INPUT_CHARS: Final[int] = 12_000
MAX_OUTPUT_TOKENS: Final[int] = 400


def load_dotenv_if_available() -> None:
    """Best-effort `.env` loader. No-op if python-dotenv isn't installed."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def build_client() -> OpenAI:
    """Construct an OpenAI client pointed at the configured DO endpoint."""
    api_key = os.environ.get("DO_INFERENCE_KEY")
    if not api_key:
        raise ConfigurationError(
            "DO_INFERENCE_KEY is not set. Copy .env.example to .env and add "
            "your Digital Ocean model access key."
        )
    base_url = os.environ.get("DO_BASE_URL", DEFAULT_BASE_URL)
    return OpenAI(api_key=api_key, base_url=base_url, timeout=REQUEST_TIMEOUT_S)


def resolve_model(override: str | None) -> str:
    """Pick a model: explicit arg > env > package default."""
    return override or os.environ.get("DO_MODEL", DEFAULT_MODEL)
