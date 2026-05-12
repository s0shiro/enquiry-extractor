"""CLI entry point: `python -m app`.

Exit codes:
    0 — success
    2 — bad input
    3 — configuration error
    4 — provider error
    5 — malformed model response
  130 — interrupted (Ctrl-C)
"""

from __future__ import annotations

import logging
import sys

from .exceptions import (
    ConfigurationError,
    MalformedResponseError,
    ProviderError,
)
from .extractor import extract_enquiry


def _read_from_user() -> str:
    """Interactive paste-then-EOF prompt. Returns the entered text."""
    eof_hint = "Ctrl-Z then Enter" if sys.platform == "win32" else "Ctrl-D"
    print(
        f"Paste the enquiry text below, then press {eof_hint} on a new line "
        "to submit:\n",
        file=sys.stderr,
    )
    try:
        return sys.stdin.read()
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(130)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )

    interactive = sys.stdin.isatty()
    text = _read_from_user() if interactive else sys.stdin.read()

    if interactive:
        char_count = len(text.strip())
        print(
            f"\n[Submitted: {char_count} characters] Extracting...\n",
            file=sys.stderr,
            flush=True,
        )

    try:
        result = extract_enquiry(text)
    except ValueError as e:
        print(f"Bad input: {e}", file=sys.stderr)
        return 2
    except ConfigurationError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 3
    except ProviderError as e:
        print(f"Provider error: {e}", file=sys.stderr)
        return 4
    except MalformedResponseError as e:
        print(f"Malformed response: {e}", file=sys.stderr)
        return 5

    print(result.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
