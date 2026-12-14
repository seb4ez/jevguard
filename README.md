# JevGuard

Deterministic decision runtime, local SHA-256 caching, and probability calibration for closed-set Decision APIs — built strictly on the Python standard library with zero external dependencies.

Originally built for TypeSafe AI (`jev-latest`), JevGuard now works across the major Decision API providers through a single interface:

| Provider | Default Model | Endpoint | Auth Env Var |
| :--- | :--- | :--- | :--- |
| **TypeSafe AI (Jev)** | `jev-latest` | `https://api.typesafe.ai/v1/systemone` | `TYPESAFE_API_KEY` |
| **Google Gemini Decisions** | `gemini-decision-1` | `https://generativelanguage.googleapis.com/v1beta/decisions` | `GEMINI_API_KEY` |
| **SubQ Snap** | `subq-snap-1.3` | `https://api.subq.ai/v1/systemone` | `SUBQ_API_KEY` |

---

## Why Use a Guardrail Layer for Decision Models?

Decision models (`noul`, `choice`, `score`) avoid free-form text generation, which makes them fast and structured. In production, three things still break:

1. **Forced choice on out-of-distribution inputs**: Without a neutral escape option, a categorical `choice` question picks the least-bad label instead of admitting uncertainty. JevGuard automatically injects `UNRESOLVED_OR_OTHER` unless `closed_world=True`.
2. **Flat or borderline probabilities**: A `0.52` vs `0.48` split should not trigger an automated side effect. `ResponseCalibrator` flags low confidence, flat distributions, booleans, and out-of-range values as `AMBIGUOUS_STATE`.
3. **Repeated identical states**: Agents often re-evaluate the same payload with different `trace_id` or `timestamp` fields. `DeterministicCache` masks volatile keys and serves repeat queries from RAM/SQLite in under a millisecond.

---

## Installation

```bash
pip install jevguard-core
```

Requires Python 3.9+. Zero runtime dependencies.

---

## Quick Start

### TypeSafe AI (Jev)

```python
from jevguard import JevGuardClient, Choice, Noul

client = JevGuardClient()  # reads TYPESAFE_API_KEY

res = client.evaluate(
    state={"user_msg": "Double charge on my invoice #402", "timestamp": 1734200000},
    questions={
        "is_billing": Noul("Is this message about billing or a refund?"),
        "route": Choice(
            "Which queue should handle this?",
            {"billing": "Invoices and refunds", "support": "General help"},
        ),
    },
)

if not res.has_ambiguity:
    print(res.answers["route"].choice, res.answers["is_billing"].noul)
```

### Google Gemini Decisions (`gemini-decision-1`)

Passing `provider="gemini"` or any `gemini-*` model switches the wire adapter automatically (`x-goog-api-key` header and `"input"` context field):

```python
from jevguard import JevGuardClient, Choice, Score

client = JevGuardClient(provider="gemini")  # reads GEMINI_API_KEY

res = client.evaluate(
    state="Customer reports the item arrived cracked.",
    questions={
        "queue": Choice(
            "Which support queue owns this?",
            {"billing": "Payment issues", "replacements": "Damaged or missing items"},
        ),
        "urgency": Score(
            "Rate ticket urgency.",
            {"low": "General inquiry", "high": "Broken item or financial loss"},
        ),
    },
)
```

### SubQ Snap (`subq-snap-1.3`)

```python
from jevguard import JevGuardClient, Noul

client = JevGuardClient(provider="subq")  # reads SUBQ_API_KEY

res = client.evaluate(
    state="Patient reports fever and shortness of breath.",
    questions={
        "escalate": Noul(
            "Should a nurse review this immediately?",
            criteria={"true": "Breathing trouble", "false": "Stable symptoms"},
        )
    },
)
```

---

## CLI Usage

```bash
jevguard --provider gemini --state '{"msg":"Refund please"}' --rules '{"refund":{"type":"noul","instructions":"Is this a refund request?"}}'
```

Or pipe JSON via stdin:

```bash
echo '{"state":{"cmd":"rm -rf /"},"questions":{"safe":{"type":"noul","instructions":"Is this safe?"}}}' | jevguard --provider subq
```

---

## Running Offline Tests

All unit tests run locally without live API keys:

```bash
python -m unittest discover -v
```

## License

MIT
