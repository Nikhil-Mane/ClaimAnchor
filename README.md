# ClaimAnchor: Grounded or Not

ClaimAnchor checks whether an AI-generated answer is backed by a reference policy. It splits the answer into claims and gives each one a verdict, the evidence it matched and a short reason.

It is deterministic and uses only the Python standard library: no paid API, no AI model and no third-party packages. Use it from a web page, the command line or Python.

**About the name:** every claim has to be *anchored* to evidence in the reference.

## Contents

- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [Web interface](#web-interface)
- [Command line](#command-line)
- [Verdicts](#verdicts)
- [Sample input and output](#sample-input-and-output)
- [How matching works](#how-matching-works)
- [Tested scenarios](#tested-scenarios)
- [Tests](#tests)
- [Deploy with Docker](#deploy-with-docker)
- [HTTP API](#http-api)
- [Use from Python](#use-from-python)
- [Project structure](#project-structure)
- [Optional features](#optional-features)
- [Known limitations](#known-limitations)
- [With more time](#with-more-time)
- [Troubleshooting](#troubleshooting)

## Prerequisites

Python 3.8 or newer, **or** Docker. There is nothing else to install.

## Quick start

From the project folder, run:

```powershell
python grounded_checker.py --serve
```

Then open <http://localhost:8000>. Press `Ctrl+C` to stop.

To see results in the terminal instead:

```powershell
python grounded_checker.py --demo
```

## Web interface

1. Paste the reference policy and the answer, or use **Open file**. **Load example** fills in both.
2. Optionally tick **Show contradicted and off-topic**.
3. Press **Check claims**.
4. Read the verdict, evidence and reason for each claim. **Download JSON** saves the report.

The page follows your light or dark theme and works on narrow screens. Text is sent only to the ClaimAnchor server you started, and is not saved.

## Command line

Check two files (UTF-8 text, up to 1 MB each):

```powershell
python grounded_checker.py --reference samples/policy.txt --answer samples/answer.txt
```

Or pass text directly:

```powershell
python grounded_checker.py --reference-text "Refunds are allowed within 30 days." --answer-text "Refunds are allowed within 60 days."
```

| Option | Purpose |
| --- | --- |
| `--reference FILE`, `--reference-text TEXT` | The reference policy |
| `--answer FILE`, `--answer-text TEXT` | The answer to check |
| `--extended` | Also report `contradicted` and `off_topic` |
| `--demo` | Run the built-in examples |
| `--serve` | Start the web interface |
| `--host`, `--port` | Web server address (default `127.0.0.1:8000`) |
| `--version`, `--help` | Version and usage |

Reports are printed as JSON. Invalid input prints a message and exits with code 2. `python -m claimanchor` works the same way, and after `pip install .` so does `claimanchor`.

### Writing a reference

- Write one fact per sentence or list item.
- Lines starting with `#` are treated as headings and ignored.
- Start a line with `[REQUIRED]` if a good answer must mention it.

## Verdicts

Each sentence of the answer is one claim.

| Verdict | Meaning |
| --- | --- |
| `supported` | Every key term, number and negation is matched by the reference. A two-part sentence is also supported if each part is matched separately. |
| `partially_supported` | One part is supported and another is not, or at least half of the key terms match with no number or negation mismatch. |
| `unsupported` | The reference does not establish the claim, including when a number or negation conflicts. |
| `contradicted` | Extended mode only. Same topic, but a different number or a reversed negation. |
| `off_topic` | Extended mode only. No key terms in common with the reference. |

## Sample input and output

[samples/policy.txt](samples/policy.txt):

```text
[REQUIRED] Customers may request a refund within 30 days of purchase.
A receipt is required for every refund.
Gift cards cannot be refunded.
Standard shipping takes 5 business days.
```

Answer: `Standard shipping takes 2 business days.`

```json
{
  "claims": [
    {
      "claim": "Standard shipping takes 2 business days.",
      "verdict": "unsupported",
      "evidence": "Standard shipping takes 5 business days.",
      "reason": "Claim says 2 day(s); reference says 5 day(s)."
    }
  ],
  "missing_required_facts": [
    "Customers may request a refund within 30 days of purchase."
  ]
}
```

[claimanchor/examples.py](claimanchor/examples.py) holds the self-written examples: supported, unsupported, partially supported and a multi-sentence answer.

## How matching works

1. Split the reference and the answer into sentences.
2. Normalise: lowercase, drop punctuation and filler words, expand `n't`, convert number words to digits, strip common suffixes and apply a small synonym table. Negation, words such as `only` and `all`, and conditions such as `within` and `must` are kept.
3. Compare each claim with every reference sentence and pick the best: full support first, then the largest share of claim terms found.
4. Check numbers with their units (`30 days` is not `60 days` or `30 months`) and check negation (`can` is not `cannot`).
5. If a claim is not fully supported as a whole, split it at `and`, `but`, `;` and similar, and judge the parts separately.

Full support deliberately requires **all** key terms, so an added detail such as "by phone" is not waved through. The cost is that honest paraphrases are often downgraded.

## Tested scenarios

Extended mode, against: *"Express shipping costs $15. Members get a 10% discount. Gift cards cannot be refunded. Standard shipping takes 5 business days."*

| Answer | Verdict | What it checks |
| --- | --- | --- |
| EXPRESS SHIPPING COSTS $15! | `supported` | Case and punctuation |
| Express shipping fee is 15 dollars. | `supported` | Synonym and currency format |
| Express shipping costs $25. | `contradicted` | Wrong price |
| Members get a 10 percent discount. | `supported` | `%` and "percent" |
| Members get a 50% discount. | `contradicted` | Wrong percentage |
| Gift cards are non-refundable. | `supported` | Same negation, different wording |
| Gift cards are refundable. | `contradicted` | Reversed negation |
| Standard shipping takes 5.0 business days. | `supported` | Number formats |
| Express shipping takes 5 business days. | `partially_supported` | Detail moved to the wrong subject |
| We love penguins. | `off_topic` | Unrelated claim |

Without extended mode, `contradicted` and `off_topic` cases are reported as `unsupported`.

## Tests

```powershell
python -m unittest
```

| File | Covers |
| --- | --- |
| `tests/test_text.py` | Sentence and clause splitting, normalisation |
| `tests/test_facts.py` | Negation and numbers |
| `tests/test_checker.py` | Examples, verdicts, scenarios, required facts |
| `tests/test_cli.py` | Arguments, files, error handling |
| `tests/test_web.py` | Pages, API, limits, security headers |

## Deploy with Docker

Start Docker, then from the project folder:

```powershell
docker compose up -d --build
```

Open <http://localhost:8000>. To view logs or stop:

```powershell
docker compose logs -f
docker compose down
```

The tests run during the image build, and a failing test stops it. The container runs as a non-root user, with a read-only filesystem and a health check. Compose restarts it automatically until you run `docker compose down`.

Without Compose:

```powershell
docker build -t claimanchor .
docker run --rm -p 127.0.0.1:8000:8000 claimanchor
```

Command-line use in a container:

```powershell
docker run --rm --network none claimanchor --demo
docker run --rm --network none -v "${PWD}/samples:/data:ro" claimanchor --reference /data/policy.txt --answer /data/answer.txt
```

> **Before exposing it to others:** ClaimAnchor has no login, HTTPS or rate limiting, and the published port is limited to your own computer. For a shared or public deployment, put it behind a reverse proxy that provides all three.

## HTTP API

| Request | Result |
| --- | --- |
| `POST /api/check` | Check an answer |
| `GET /api/example` | Example reference and answer |
| `GET /health` | `{"status": "ok", "version": "..."}` |

Send `Content-Type: application/json`:

```json
{"reference": "Refunds are allowed within 30 days.", "answer": "Refunds are allowed within 60 days.", "extended": true}
```

PowerShell example:

```powershell
$body = @{ reference = "Refunds are allowed within 30 days."; answer = "Refunds are allowed within 60 days." } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/api/check -Method Post -ContentType "application/json" -Body $body
```

Limits: 100 KB per request and 200 sentences each for the reference and answer. Errors return `{"error": "..."}` with status 400, 404, 411, 413, 415 or 500.

## Use from Python

```python
from claimanchor import check

report = check("Refunds are allowed within 30 days.", "Refunds are allowed within 60 days.")
print(report["claims"][0]["verdict"])  # unsupported
```

## Project structure

```text
.
├── claimanchor/          Application package
│   ├── vocabulary.py     Word lists, markers and thresholds
│   ├── text.py           Sentence splitting and normalisation
│   ├── facts.py          Negation and number checks
│   ├── models.py         Verdict, Match and ClaimResult types
│   ├── matching.py       Best-evidence selection
│   ├── verdicts.py       Verdict rules and reasons
│   ├── checker.py        check(), the public entry point
│   ├── cli.py            Command-line interface
│   ├── examples.py       Example policy and answers
│   └── web/              HTTP server and static page
├── tests/                Unit tests
├── samples/              Sample input files
├── grounded_checker.py   Launcher script
├── Dockerfile            Test and runtime build stages
├── compose.yaml          Local deployment
└── pyproject.toml        Package metadata
```

## Optional features

Beyond the core assessment:

- **Contradictions** (extended mode): number, unit and negation mismatches.
- **Off-topic claims** (extended mode).
- **Omitted required facts:** a `[REQUIRED]` line that no claim fully supports is listed in `missing_required_facts`.
- **Web interface, JSON API and Docker deployment.**

## Known limitations

- It matches words, not meaning. "You get your money back within a month" is not recognised as a 30-day refund.
- Shared words do not prove support. Swapped roles or reordered words can still be marked `supported`.
- Leaving out a condition ("refunds within 30 days" when the policy adds "if unused") can still be marked `supported`.
- Questions and fragments are treated as claims, so a one-word answer such as "Refund." can be marked `supported`.
- Clause splitting is crude, and a clause that relies on an earlier subject may be marked unsupported.
- Facts spread over several reference sentences are not combined within a clause.
- Limits and ranges are not reasoned about: "within 10 days" is not inferred from "within 30 days".
- Contradiction detection does not cover incompatible names, such as "standard" versus "express".
- A "no" belonging to another phrase can cause a false negation mismatch.
- English only, with small hand-written word and synonym lists.

## With more time

I would replace simple token overlap with semantic similarity or a local entailment model, while keeping the explicit checks for numbers and negation.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `could not start the server on port 8000` | Another program is using the port, possibly the Docker container. Use `--port 8001` or run `docker compose down`. |
| Docker cannot connect to the API | Start Docker Desktop and wait until it is running. |
| `files must be UTF-8` | Save the file with UTF-8 encoding. |
| Compose asks for `--allow=fs.read` in Git Bash | Run the command from PowerShell. |
