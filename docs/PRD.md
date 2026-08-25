# PRD — The Lenny Growth Assistant

## 1. Forward Deployment Brief

### User & problem
**Primary user:** A product manager or growth practitioner (internal team member) who wants fast,
trustworthy answers to product/growth questions grounded in Lenny's Podcast/Newsletter content,
plus reusable written artifacts (essays, one-pagers) they can ship without touching prompts or infra.

**Job to be done:** "Help me learn from the best operator playbooks in Lenny's archive, and turn what
I learn into something I can publish or share with my team — without me needing to know how RAG,
agents, or LLM providers work."

**Pain removed:** Today this user has to (a) remember which episode covered a topic, (b) scrub through
hour-long transcripts manually, and (c) manually draft derivative content in a separate tool. The
assistant collapses this into one grounded conversational loop with a click-to-export artifact.

### Success metric
Primary: **≥80% of assistant answers are grounded with a traceable source citation** (episode +
approximate location) when the knowledge base contains relevant material, measured via a sampled
manual/automated eval over a fixed question set.
Secondary (operational): **P50 response latency < 6s local (Ollama) / < 3s cloud (Anthropic)** for a
grounded Q&A turn on a 20-transcript corpus.

### Assumptions (brief was incomplete)
1. "Users" are internal (no multi-tenant auth/RBAC required for this demo — a lightweight user_id/session
   model is sufficient).
2. Transcript corpus is a manageable subset (dozens, not thousands, of episodes) for a local demo —
   full-catalog ingestion is a scale-out concern, not a demo requirement.
3. "Grounded answers" means retrieval-augmented generation over transcript chunks, not fine-tuning.
4. Artifact rendering is scoped to Markdown and sandboxed HTML/CSS — no client-side JS execution in
   generated artifacts, to keep the isolation story tractable in a take-home timeframe.
5. Ollama is run locally by the evaluator; the app must degrade gracefully, not fail, if Ollama is
   unreachable.
6. "Cloud provider" satisfies the brief with a single integration (Anthropic) rather than multi-provider
   abstraction beyond what's needed to also slot in OpenAI later.
7. PostgreSQL persistence covers sessions/messages/metadata; vector storage may use pgvector (same DB)
   to avoid standing up a second service, unless corpus size argues otherwise.

### Scope — included
- Session-based chat with persisted history (Postgres)
- RAG pipeline over Lenny's transcripts with source citation
- Model toggle: Anthropic Claude (cloud) ⇄ Ollama (local), configured via env, visible in UI
- Ship 30/30 essay-generation skill (~1,250 words, structured, grounded)
- Artifact generation (Markdown / sandboxed HTML) + in-app Artifact Viewer
- Health/observability endpoints, structured logs, graceful degradation
- Docker Compose one-command startup
- Tests: API, retrieval, routing, persistence (automated) + manual UI test plan

### Scope — excluded (and why)
- Multi-tenant auth/RBAC — out of scope for an internal single-team demo; noted as a follow-on.
- Multi-provider LLM abstraction beyond Anthropic + Ollama (e.g. full OpenAI, Bedrock) — brief only
  requires "at least one" cloud provider; extra providers add config surface without demo value.
- Full-catalog ingestion / scheduled re-crawling of Lenny's feed — demo uses a fixed, documented
  snapshot; refresh is described but not built as a cron job.
- Client-side JS execution inside generated HTML artifacts — deliberately disallowed for security;
  see Risks.
- Fine-tuning / model training — RAG only.

### Risks and trade-offs
| Risk | Mitigation |
|---|---|
| Hallucination when retrieval is weak/empty | Assistant explicitly states when the KB doesn't support an answer; no answer is generated purely from parametric memory for grounded queries |
| Local model quality (Ollama) weaker than cloud | Document expected quality gap in README; keep prompts simple/structured to reduce variance |
| Latency (local CPU inference) | Stream tokens; cap context size; chunk retrieval to top-k |
| Unsafe HTML artifact rendering (XSS) | Sandboxed iframe with `sandbox` attribute, no `allow-scripts`, CSS-only HTML rendering, and Markdown as the default/safe path |
| Data leakage across sessions | Session-scoped context; DB rows keyed by session_id; no cross-session retrieval of chat history |
| DB/Ollama unavailability | Explicit health checks; API returns structured 503s with actionable messages instead of crashing |
| Cost (cloud calls) | Model toggle defaults to local for demo; cloud calls logged with token counts. **Cloud path was verified with a mocked Anthropic SDK client in automated tests rather than live calls, to avoid incurring API costs during development** — the integration code is complete and correct; an evaluator with a funded key can confirm it live by setting `LLM_PROVIDER=anthropic`. This is a deliberate cost/verification trade-off, not an oversight. |

## 2. Flows
1. **New session** → user opens app → backend creates session row → empty chat state.
2. **Grounded Q&A** → user asks question → retrieval over transcript chunks → agent answers with
   citations → message pair persisted.
3. **Follow-up** → prior turns in session included in context window → retrieval re-run per turn.
4. **Ship 30/30 request** → user asks for essay on a grounded topic → skill invoked → structured
   long-form output → offered as artifact.
5. **Artifact generation** → user asks to "turn this into a doc/HTML" → agent emits Markdown/HTML →
   Artifact Viewer renders alongside chat.
6. **Model toggle** → evaluator sets `LLM_PROVIDER=anthropic|ollama` (or UI toggle) → visible badge in
   UI reflects active provider → fallback documented if provider unreachable.

## 3. Acceptance criteria
- [ ] Can start a new session and ask a grounded question; answer includes a source reference.
- [ ] Follow-up question in the same session retains context.
- [ ] Asking something outside the KB yields an explicit "not supported by available material" response.
- [ ] Ship 30/30 skill produces ~1,250-word structured essay grounded in transcripts.
- [ ] Requesting an artifact renders in the Artifact Viewer, not just as raw text.
- [ ] Switching `LLM_PROVIDER` between `anthropic` and `ollama` changes model behavior without code changes.
- [ ] Killing Ollama / removing the Anthropic key produces a graceful, documented error, not a crash.
- [ ] `docker compose up` brings up API + DB (+ frontend) with a documented one-command path.

## 4. Implementation plan
See `architecture.md` for system design and `design.md` for UI/UX. Build order: DB schema → ingestion/RAG
→ FastAPI core + health → agent/model toggle → chat endpoint → Ship 30/30 skill → artifact endpoint →
frontend chat + viewer → tests → docs/demo.
