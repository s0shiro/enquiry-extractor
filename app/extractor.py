"""The `extract_enquiry` function and the response-parsing it relies on."""

from __future__ import annotations

import json
import logging
from typing import Any

from openai import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    BadRequestError,
    OpenAI,
    RateLimitError,
)
from pydantic import ValidationError

from .config import (
    MAX_INPUT_CHARS,
    MAX_OUTPUT_TOKENS,
    build_client,
    load_dotenv_if_available,
    resolve_model,
)
from .exceptions import MalformedResponseError, ProviderError
from .prompt import build_system_prompt, wrap_user_text
from .schema import EnquiryExtraction

log = logging.getLogger(__name__)

load_dotenv_if_available()


def extract_enquiry(
    text: str,
    *,
    model: str | None = None,
    client: OpenAI | None = None,
) -> EnquiryExtraction:
    """Extract sender name, request type, urgency, and summary from `text`.

    Args:
        text:   Raw enquiry text (e.g. an email body).
        model:  Override the model name. Defaults to env `DO_MODEL` or the
                package default (`llama3.3-70b-instruct`).
        client: Pre-built OpenAI client. If `None`, one is built from env.
                Mainly an injection point for tests.

    Returns:
        An `EnquiryExtraction` validated against the schema.

    Raises:
        ValueError:                `text` is empty, whitespace, or too long.
        ConfigurationError:        Required env vars are missing.
        ProviderError:             Auth, rate-limit, network, or upstream API failure.
        MalformedResponseError:    Model returned non-JSON or schema-invalid output.
    """
    _validate_input(text)

    chat_client = client or build_client()
    chat_model = resolve_model(model)

    response = _call_inference(chat_client, chat_model, text)
    return _parse_response(response)


def _validate_input(text: str) -> None:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("`text` must be a non-empty string.")
    if len(text) > MAX_INPUT_CHARS:
        raise ValueError(
            f"`text` is {len(text)} chars; max supported is {MAX_INPUT_CHARS}."
        )


def _call_inference(client: OpenAI, model: str, text: str) -> Any:
    """Issue the chat-completion request, translating SDK errors to ProviderError."""
    try:
        return client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": build_system_prompt()},
                {"role": "user", "content": wrap_user_text(text)},
            ],
            temperature=0,
            max_tokens=MAX_OUTPUT_TOKENS,
            response_format={"type": "json_object"},
        )
    except AuthenticationError as e:
        raise ProviderError(f"Authentication failed: {e}") from e
    except RateLimitError as e:
        raise ProviderError(f"Rate limit hit: {e}") from e
    except APIConnectionError as e:
        raise ProviderError(f"Could not reach inference endpoint: {e}") from e
    except BadRequestError as e:
        raise ProviderError(f"Inference endpoint rejected the request: {e}") from e
    except APIError as e:
        raise ProviderError(f"Inference endpoint returned an error: {e}") from e


def _parse_response(response: Any) -> EnquiryExtraction:
    """Pull the JSON payload out of the SDK response and validate it."""
    if not getattr(response, "choices", None):
        raise MalformedResponseError("Inference response contained no choices.")

    raw = response.choices[0].message.content
    if not raw or not raw.strip():
        raise MalformedResponseError("Inference response was empty.")

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        preview = raw[:300].replace("\n", " ")
        raise MalformedResponseError(
            f"Model output was not valid JSON ({e.msg} at pos {e.pos}). "
            f"First 300 chars: {preview!r}"
        ) from e

    try:
        return EnquiryExtraction.model_validate(payload)
    except ValidationError as e:
        flat = "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
            for err in e.errors()
        )
        raise MalformedResponseError(
            f"Model output didn't match the expected schema: {flat}"
        ) from e
