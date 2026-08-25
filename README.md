# The Lenny Growth Assistant

A full-stack, AI-powered conversational assistant that answers product & growth questions grounded in
Lenny's Podcast/Newsletter transcripts, drafts Ship 30/30-style essays, and generates Markdown/HTML
artifacts rendered in an in-app viewer.

See `docs/PRD.md`, `docs/architecture.md`, and `docs/design.md` for the full discovery brief, system
design, and UI/UX rationale.

## Architecture at a glance

```
Frontend (React/Vite) ⇄ FastAPI backend ⇄ PostgreSQL + pgvector
                              │
                              ├── Anthropic Claude (cloud, optional)
                              └── Ollama (local, mandatory for the demo)
```

- **Backend**: FastAPI, SQLAlchemy (async), PostgreSQL with `pgvector` for embeddings.
- **RAG**: transcripts chunked → embedded locally (sentence-transformers, no cloud key required) →
  stored in `transcript_chunks` → retrieved by cosine similarity per question.
- **Model toggle**: `LLM_PROVIDER=anthropic|ollama` in `.env` — no code changes needed to switch.
- **Artifacts**: Markdown rendered via a non-HTML-executing renderer; HTML rendered in a sandboxed
  `<iframe>` with `allow-scripts` deliberately omitted, plus server-side sanitization as defense in depth.

Full detail in `docs/architecture.md`.

## Prerequisites

- Docker + Docker Compose
- [Ollama](https://ollama.com) installed and running **on the host machine** (not containerized — it
  needs direct hardware access; the API container reaches it via `host.docker.internal`)
- (Optional) an Anthropic API key, only if you want to exercise the cloud path

## Quickstart (local demo — Ollama, mandatory path)

```bash
# 1. Pull a model Ollama can run comfortably on your machine
ollama pull llama3.1:8b
ollama serve   # if not already running as a service

# 2. Configure environment
cp .env.example .env
# Defaults already point LLM_PROVIDER=ollama — no edits required for the local demo.

# 3. Bring everything up
docker compose up --build

# 4. Initialize the database schema (first run only)
docker compose exec api python /app/../scripts/init_db.py
# (or, running from host with a local venv: python scripts/init_db.py)

# 5. Ingest transcripts
# Place transcript .txt/.md files in backend/data/raw/ (see "Transcript ingestion" below), then:
python scripts/ingest_transcripts.py
```

Then open:
- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Using the cloud provider (Anthropic) — optional

The cloud path is fully implemented and unit-tested (see `backend/tests/test_llm_routing.py`, which
verifies the Anthropic request/response handling against a mocked SDK client). **Live verification was
intentionally not run against the real Anthropic API during development, to avoid incurring costs** —
this is documented as a deliberate trade-off in `docs/PRD.md`.

To exercise it live:
```bash
# in .env:
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-sonnet-4-6   # or claude-haiku for a cheaper smoke test
```
Restart the API container. The `/config` endpoint and the UI provider badge will reflect the change.

## Transcript ingestion

1. Add transcript files to `backend/data/raw/` as `.txt` or `.md`, one per episode. Optional front-matter:
   ```
   ---
   title: Episode Title
   url: https://...
   ---
   <transcript text>
   ```
   Without front-matter, the filename is used as the title.
2. Run `python scripts/ingest_transcripts.py`.
3. Re-running is idempotent — unchanged files (by content checksum) are skipped; changed files are
   re-chunked and re-embedded.

Embeddings run locally via `sentence-transformers` (`all-MiniLM-L6-v2` by default) — no cloud key
required for ingestion, even if you're using the Anthropic provider for chat.

## Environment variables

See `.env.example` for the full annotated list. Required: `DATABASE_URL`, `LLM_PROVIDER`. Everything
else has a safe default.

## Running tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

- `test_chunking.py`, `test_llm_routing.py`, `test_artifact_sanitization.py` run with no external
  dependencies (DB, network) required.
- `test_api_contracts.py` requires a live test database — set `TEST_DATABASE_URL` and run
  `python scripts/init_db.py` against it first; otherwise these tests are automatically skipped.

Manual UI test plan: `docs/manual_test_plan.md`.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `/health` reports `llm_reachable: false`, provider=ollama | Ollama not running, or model not pulled | `ollama serve`; `ollama pull <model>`; confirm `OLLAMA_BASE_URL` is reachable from inside the container (`host.docker.internal` on Docker Desktop; on native Linux you may need to add the host IP instead — see Docker docs for `host-gateway` on your platform) |
| `/chat` returns 503 `provider_unavailable`, provider=anthropic | Missing/invalid `ANTHROPIC_API_KEY` | Set the key in `.env` and restart the `api` container, or switch back to `LLM_PROVIDER=ollama` |
| Chat answers say "not supported by available material" for everything | No transcripts ingested yet | Run `scripts/ingest_transcripts.py`; confirm `backend/data/raw/` has files |
| `docker compose up` fails on `db` health check | Port 5432 already in use locally | Stop any local Postgres, or change the host port mapping in `docker-compose.yml` |
| Artifact HTML looks stripped down | Expected — sanitizer removes scripts/handlers/external resources by design | See `docs/architecture.md` §7 (Security) |
| First ingestion run is slow | `sentence-transformers` downloads its model weights on first use | One-time cost; subsequent runs are fast |

## Extending this system

- **Migrations**: this demo uses `scripts/init_db.py` (`create_all`) for simplicity. For production,
  replace with Alembic migration history.
- **Multi-provider**: `LLMClient` is a small interface — adding OpenAI/Bedrock means one new adapter
  class, no changes elsewhere.
- **Scheduled re-ingestion**: `ingest_transcripts.py` is idempotent and safe to run on a cron/schedule
  against a growing transcript archive.
- **Auth**: sessions currently use a free-text `user_id`; swap in real auth by validating it upstream
  of the `/sessions` and `/chat` routes.

## Repository structure

```
backend/          FastAPI app, agents, skills, RAG pipeline, tests
frontend/          React chat UI + Artifact Viewer
docs/               PRD, architecture, design docs, manual test plan
scripts/            DB init + transcript ingestion
agent-transcripts/  Coding-agent session logs (see that folder's README)
docker-compose.yml  One-command startup (api + db + frontend)
.env.example        Environment variable template
```
