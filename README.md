# Magicpin VERA AI Challenge Submission

Team: Vera-Pro-Deepmind  
Version: 2.0.0

## What This Builds

This repository implements Vera as a deterministic merchant-growth message engine for the magicpin challenge. It accepts category, merchant, trigger, and optional customer contexts, then composes the next WhatsApp action with a grounded body, CTA, sender identity, suppression key, and rationale.

The implementation optimizes for the official rubric: specificity, category fit, merchant fit, trigger relevance, and engagement compulsion.

## Challenge Contract

The HTTP server exposes the required judge endpoints:

- `POST /v1/context` stores category, merchant, customer, and trigger payloads with idempotent version handling.
- `POST /v1/tick` ranks active triggers and returns up to the official 20 actions per tick.
- `POST /v1/reply` handles replay turns with deterministic intent routing.
- `GET /v1/healthz` reports liveness and loaded-context counts.
- `GET /v1/metadata` identifies the bot.

`bot.py` also exposes the required direct function:

```python
def compose(category: dict, merchant: dict, trigger: dict, customer: dict | None = None) -> dict:
    ...
```

## AI And Decision Architecture

The proactive composer is deterministic and template-plus-context driven, not a generic free-form prompt. It selects messages from trigger families such as research digest, CDE opportunity, performance dip/spike, competitor opened, festival, milestone, GBP verification, supply alert, appointment reminder, recall, refill, lapsed-customer winback, and planning intent.

Important safeguards:

- Customer-scoped triggers send as `merchant_on_behalf`; merchant-scoped triggers send as `vera`.
- Outputs avoid inventing audience counts when only view metrics are available.
- Sparse generated triggers degrade to grounded fallback copy instead of crashing.
- Suppression keys prevent duplicate proactive sends.
- Replay handling detects stop/hostility, delay, commitment, auto-replies, and off-topic GST/tax requests before model generation.
- LLM temperature is forced to `0.0`; reply generation has deterministic fallbacks if the LLM is unavailable.
- Runtime state defaults to in-memory so a fresh judge run cannot be polluted by old database state. PostgreSQL/Supabase persistence is opt-in with `USE_DATABASE=true`.

## Local Setup

```bash
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\python backend\app\main.py 8080
```

Then call:

```bash
python bot.py http://localhost:8080
```

## Tests And Submission Artifact

```bash
venv\Scripts\python -m compileall backend bot.py scripts
venv\Scripts\python scripts\test_phase1.py
venv\Scripts\python scripts\test_phase2_simple.py
venv\Scripts\python scripts\test_phase2.py
venv\Scripts\python scripts\generate_submission.py
```

`scripts/generate_submission.py` reads `expanded_dataset/test_pairs.json`, composes all 30 canonical outputs through `bot.compose(...)`, and writes a valid challenge-format `submission.jsonl`.

## Deployment Notes

The server is a lightweight threaded HTTP service and can run on Vercel through `api/index.py`, Docker, or any public host that routes to `/v1/*`. Keep the process warm for the judge window because context is intentionally held in runtime state by default.

## Tradeoffs

The submission favors deterministic, grounded behavior over elaborate agent orchestration. LLM assistance is limited to replay text when configured, while critical routing, sender identity, suppression, and failure handling remain deterministic. More real production data would improve offer selection, available slots, consent rules, and exact ROI estimates.
