# Architecture — The Lenny Growth Assistant

## 1. System overview

```
┌─────────────┐      ┌──────────────────┐      ┌────────────────────┐
│  Frontend    │◄────►│   FastAPI backend │◄────►│  PostgreSQL (+pgvector) │
│ (chat + artifact viewer) │  │  - /chat          │      │  sessions, messages, │
└─────────────┘      │  - /sessions       │      │  transcript_chunks   │
                      │  - /artifacts      │      └────────────────────┘
                      │  - /health         │
                      │  - agent layer     │──────► Anthropic API (cloud)
                      │  - RAG retriever   │──────► Ollama (local)
                      └──────────────────┘
```

## 2. Database schema (PostgreSQL)

- **sessions**(id UUID PK, user_id TEXT, created_at, updated_at, metadata JSONB)
- **messages**(id UUID PK, session_id FK, role TEXT[user|assistant|system], content TEXT,
  citations JSONB, provider TEXT, model TEXT, created_at)
- **transcripts**(id UUID PK, episode_title TEXT, episode_url TEXT, source_path TEXT,
  ingested_at, checksum TEXT)
- **transcript_chunks**(id UUID PK, transcript_id FK, chunk_index INT, content TEXT,
  embedding VECTOR(1536), start_offset, end_offset)
- **artifacts**(id UUID PK, session_id FK, type TEXT[markdown|html], title TEXT,
  content TEXT, created_at)

pgvector extension used for `transcript_chunks.embedding` to avoid a second vector-store service in
the demo footprint. Indexed via IVFFlat/HNSW for approximate nearest-neighbor search.

## 3. API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/sessions` | create a new chat session |
| GET | `/sessions/{id}` | fetch session + message history |
| POST | `/chat` | send a message, get grounded response + citations |
| POST | `/artifacts` | generate a Markdown/HTML artifact from conversation context |
| GET | `/artifacts/{id}` | fetch a stored artifact |
| GET | `/health` | liveness + dependency checks (DB, active LLM provider, Ollama reachability) |
| GET | `/config` | expose active provider/model (non-secret) for the UI toggle badge |

All endpoints return structured error bodies: `{ "error": { "code", "message", "detail" } }` with
appropriate HTTP status (400 validation, 404 not found, 503 dependency unavailable, 500 unexpected).

## 4. Ingestion / retrieval flow

1. **Load**: transcripts pulled from the documented source (repo/CSV) into `backend/data/raw/`.
2. **Chunk**: split by semantic boundaries (paragraph/timestamp groups), target ~500–800 tokens/chunk
   with slight overlap, preserving `episode_title` + approximate timestamp/offset for citation.
3. **Embed**: embeddings generated (Anthropic-compatible embedding model or local sentence-transformer
   fallback if no cloud key present) and stored in `transcript_chunks`.
4. **Index**: pgvector ANN index; refresh script re-ingests changed files by checksum diff.
5. **Retrieve**: top-k (default k=5) similarity search per user turn, filtered by minimum similarity
   threshold; below-threshold ⇒ "not supported by available material" path.
6. **Trace**: every chunk carries `transcript_id` + offsets, surfaced in the response's `citations[]`.

## 5. Agent routing

- **Chat agent**: default conversational RAG agent — retrieves, grounds, answers, cites.
- **Ship 30/30 skill**: a distinct agent/tool invoked when the user requests essay-style long-form
  output. Implemented as a structured skill (system prompt + formatting rules extracted from the
  Ship 30/30 guide) rather than an ad hoc prompt, so principles (hook, skimmable structure, single
  takeaway) are enforced consistently.
- **Artifact agent/tool**: takes current conversation + grounded content, emits Markdown or sandboxed
  HTML/CSS, persisted to `artifacts` and returned with a render-safe payload.
- Routing is intent-based: a lightweight classifier step (or explicit UI action) decides
  chat vs. essay vs. artifact-export, keeping each skill's prompt narrow and testable.

## 6. Model toggle (cloud ⇄ local)

- `LLM_PROVIDER` env var: `anthropic` (default cloud) or `ollama` (mandatory local demo path).
- `LLM_MODEL` env var: model name/tag for the selected provider.
- A single `LLMClient` interface abstracts both; provider-specific adapters implement `complete()`
  and `embed()`.
- `/config` and a UI badge surface the active provider/model so the evaluator always knows what's live.
- **Fallback behavior**: if `LLM_PROVIDER=anthropic` but no key is set, or `ollama` but the local
  daemon is unreachable, `/health` reports the dependency as down and `/chat` returns a 503 with a
  clear message — the app does not silently swap providers, since that would undermine the "visible
  toggle" requirement.

## 7. Security — artifact rendering

- **Markdown** is the default, safe artifact type — rendered via a sanitizing Markdown renderer
  (no raw HTML passthrough).
- **HTML artifacts** render inside an `<iframe sandbox="allow-same-origin">` — explicitly *without*
  `allow-scripts`, so embedded `<script>` tags cannot execute. CSS is permitted; JS is not.
- Generated HTML is also passed through a server-side sanitizer (deny-list of `<script>`, event
  handler attributes, `javascript:` URLs) before storage, as defense in depth beyond the iframe sandbox.
- The viewer UI labels which artifact type is active and what is/isn't permitted, so the evaluator can
  verify the isolation claim directly.

## 8. Deployment topology

- `docker-compose.yml` brings up: `api` (FastAPI), `db` (Postgres+pgvector), `frontend` (Vite/React
  dev server or static build). Ollama is expected to run on the host (documented, not containerized,
  since it needs GPU/CPU access best handled natively).
- `.env.example` documents required/optional vars: `DATABASE_URL`, `ANTHROPIC_API_KEY`,
  `LLM_PROVIDER`, `LLM_MODEL`, `OLLAMA_BASE_URL`, `EMBEDDING_PROVIDER`.

## 9. Observability

- Structured JSON logs (request id, session id, provider, latency, retrieval hit count).
- `/health` checks DB connectivity, active provider reachability, and reports degraded vs. healthy.
- Failures in retrieval, generation, or persistence are logged with enough context to reproduce
  without exposing secrets.
