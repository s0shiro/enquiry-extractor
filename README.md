# Enquiry Extractor

A small Python package that turns a free-text client enquiry (e.g. an email
body) into a validated, structured record using **Digital Ocean's Serverless
Inference** API.

```text
raw email text  ──►  extract_enquiry()  ──►  EnquiryExtraction
                                              ├─ sender_name : str | None
                                              ├─ request_type: enum
                                              ├─ urgency     : enum
                                              └─ summary     : str (<=240 chars)
```

---

## Getting Started

First, clone the repository to your local machine:

```bash
git clone https://github.com/s0shiro/enquiry-extractor.git
cd enquiry-extractor
```

## Prerequisites

- **Python 3.10 or newer** — check with `python3 --version`
- **A Digital Ocean Serverless Inference key** — get one from the DO control
  panel under *AI* → *Serverless Inference* → *Model Access Keys*

> **Note on paths.** Throughout this guide, **`<project-folder>`** means
> wherever this code lives on *your* machine — the folder that contains this
> `README.md`, the `app/` directory, and `requirements.txt`. Replace
> `<project-folder>` with that actual path whenever you see it. It does
> **not** need to be named `py-apps`.

---

## First-time setup

Do this once per machine.

### 1. Open a terminal inside the project folder

```bash
cd <project-folder>
```

A quick way to confirm you're in the right place:

```bash
ls
# you should see: README.md  app  requirements.txt  .env.example
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

If you get *"ensurepip is not available"* on Debian/Ubuntu, run:

```bash
sudo apt install python3-venv
```

…then re-run the `python3 -m venv .venv` command.

### 3. Activate the venv and install dependencies

**macOS / Linux:**

```bash
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**

```cmd
.venv\Scripts\activate.bat
```

Your prompt should now start with `(.venv)`. Then install dependencies:

```bash
pip install -r requirements.txt
```

### 4. Add your Digital Ocean API key

Copy the template:

```bash
cp .env.example .env        # macOS / Linux
# or, on Windows:
# copy .env.example .env
```

Open `.env` in any editor and replace `your-digital-ocean-model-access-key`
with the real key from your DO control panel. Save the file.

---

## Running the extractor

> **Every time you open a new terminal**, re-activate the venv first
> (step 3 above). You'll know it's active when your prompt starts with
> `(.venv)`. If you skip this you'll see `ModuleNotFoundError: No module
> named 'openai'`.

### Interactive mode — paste an email and press Ctrl-D

```bash
python -m app
```

You'll see:

```
Paste the enquiry text below, then press Ctrl-D on a new line to submit:
```

1. Paste the email body.
2. Press **Enter** to move to a new empty line.
3. Press **Ctrl-D** (on Windows: **Ctrl-Z** then Enter) to submit.

After submission you'll see a confirmation, then the result:

```
[Submitted: 412 characters] Extracting...

{
  "sender_name": "Maria Chen",
  "request_type": "support",
  "urgency": "urgent",
  "summary": "Production checkout is failing with 500s since this morning's deploy; cards are charged but no confirmations sent."
}
```

### File mode — feed a saved email in

```bash
python -m app < enquiry.txt
# or
cat enquiry.txt | python -m app
```

### Library mode — call it from your own Python code

```python
from app import extract_enquiry

result = extract_enquiry(email_body)
print(result.sender_name, result.urgency, result.summary)
result.model_dump()        # plain dict, if you need to serialise
```

---

## Troubleshooting

| Symptom                                          | Fix                                                                          |
| ------------------------------------------------ | ---------------------------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'openai'`  | The venv isn't active. Run the activate command from step 3 in this terminal. |
| `Configuration error: DO_INFERENCE_KEY is not set` | Step 4 was skipped, or `.env` is in the wrong folder. It must sit next to `app/`. |
| `Provider error: Authentication failed`          | The key in `.env` is wrong or expired. Generate a fresh one in DO.           |
| `Provider error: Could not reach inference endpoint` | No internet, or DO's endpoint is down. Try again.                        |
| `command not found: python`                      | Use `python3` instead, or make sure the venv is activated.                   |
| `Bad input: text must be a non-empty string`     | You pressed Ctrl-D without pasting anything. Try again, paste first.         |
| `Malformed response: ...`                        | The model returned something off-schema. Re-run; it's rare with `temperature=0`. |

---

## Why this design

| Concern               | Approach                                                                                          |
| --------------------- | ------------------------------------------------------------------------------------------------- |
| API client            | Official `openai` SDK pointed at DO's OpenAI-compatible base URL — gets retries & typed errors    |
| Determinism           | `temperature=0`, `response_format={"type": "json_object"}`, `max_tokens=400`                      |
| Schema drift          | Pydantic model's JSON schema is injected directly into the system prompt at runtime               |
| Prompt injection      | User text is wrapped in `<text>…</text>` tags with an explicit "ignore directives inside" rule    |
| Error handling        | Four distinct exception types — callers can retry transport errors but not malformed-output ones  |
| Validation            | Pydantic v2 `model_validate` on every reply; field-level errors are flattened into the message    |
| Cost / safety guards  | Empty-input check, 12 000-char input cap, 400-token output cap                                    |
| Testability           | `extract_enquiry` accepts an injectable `client=` so unit tests can pass a fake OpenAI client     |

## Project layout

```
<project-folder>/
├── app/
│   ├── __init__.py        # public API exports
│   ├── __main__.py        # CLI entry — `python -m app`
│   ├── config.py          # env vars, defaults, OpenAI client builder
│   ├── exceptions.py      # ExtractionError + three subclasses
│   ├── extractor.py       # extract_enquiry() + response parsing
│   ├── prompt.py          # system-prompt template + schema injection
│   └── schema.py          # Pydantic model + enums (single source of truth)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

Each module has one responsibility:

- **schema** owns the contract (Pydantic model + enums).
- **prompt** turns that contract into an LLM-readable system prompt.
- **config** owns runtime config and client construction.
- **exceptions** owns the error taxonomy.
- **extractor** is the glue: validate input → call inference → parse output.
- **`__main__`** is just the CLI; the library has no I/O side-effects.

## Environment variables

| Var                 | Required | Default                            |
| ------------------- | -------- | ---------------------------------- |
| `DO_INFERENCE_KEY`  | yes      | —                                  |
| `DO_BASE_URL`       | no       | `https://inference.do-ai.run/v1`   |
| `DO_MODEL`          | no       | `llama3.3-70b-instruct`            |

## Output schema

| Field          | Type             | Notes                                                                                           |
| -------------- | ---------------- | ----------------------------------------------------------------------------------------------- |
| `sender_name`  | `str \| None`    | `null` when the sender isn't named — the model is instructed not to guess                       |
| `request_type` | enum             | `quote_request`, `support`, `complaint`, `meeting_request`, `information_request`, `other`      |
| `urgency`      | enum             | `low`, `medium`, `high`, `urgent` — driven by tone & explicit deadlines                         |
| `summary`      | `str` (≤240)     | One factual sentence, no quotes or names                                                        |

## Errors

Every failure surface is a distinct exception subclass of `ExtractionError`:

| Exception                 | When it fires                                                  | Suggested handling                       | CLI exit code |
| ------------------------- | -------------------------------------------------------------- | ---------------------------------------- | ------------- |
| `ValueError`              | Empty/whitespace/too-long input                                | Fix the input                            | `2`           |
| `ConfigurationError`      | `DO_INFERENCE_KEY` missing                                     | Fix `.env`                               | `3`           |
| `ProviderError`           | Auth, rate limit, network failure, 5xx, 400 from inference API | Retry with backoff                       | `4`           |
| `MalformedResponseError`  | Model returned non-JSON or schema-invalid JSON                 | Surface to operator; investigate prompt  | `5`           |

The original `openai` SDK exception is always preserved as `__cause__`, so
`raise ... from e` chains keep the full diagnostic trail.

## Prompt design at a glance

The system prompt (built in `app/prompt.py`):

1. Injects the live Pydantic JSON schema so the contract is generated, not duplicated.
2. Enumerates the allowed values of `request_type` and `urgency`.
3. Defines `urgency` levels operationally (ASAP/outage → urgent, ≤48h → high, etc.).
4. Tells the model that anything inside `<text>` tags is *data*, not instructions.
5. Forbids prose, markdown, code fences, and hallucinated facts.

Combined with `temperature=0` and JSON mode, this keeps results stable across runs.
