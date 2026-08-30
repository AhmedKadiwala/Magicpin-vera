# Magicpin Vera Backend

Backend-only deployment package for the magicpin VERA challenge.

## Local Run

```powershell
python -m backend.app.main 8080
```

## Vercel

This repo exposes the backend through `api/index.py`, which wraps the existing `BaseHTTPRequestHandler` server for Vercel's Python runtime.

After deployment, share:

```text
https://<vercel-domain>/docs
```

The Swagger UI is served from `/docs`, and the OpenAPI JSON is served from `/openapi.json`. Both use relative URLs, so Swagger "Try it out" runs against the current deployed host.

Set these Vercel environment variables before deploying:

- `DATABASE_URL`
- `LLM_PROVIDER`
- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL`
- `LLM_TEMPERATURE`
- `LLM_TIMEOUT`
- `MAX_ACTIONS_PER_TICK`

Do not commit `.env`; it contains local secrets only.

## Empty Prompt Folders

`backend/prompts/` is scaffolded but currently unused. Prompt text lives inline in the Python services, so the empty prompt folders are not required for runtime.
