# Manual Test Plan — UI

Run against `docker compose up` with transcripts ingested and Ollama running.

## 1. New session
- Open http://localhost:5173.
- **Expect:** empty chat state with example prompts; provider badge shows `ollama · <model>`.

## 2. Grounded question
- Ask a question clearly covered by an ingested transcript (e.g. a topic you know is in the corpus).
- **Expect:** assistant answer with one or more citation chips showing episode titles.

## 3. Follow-up / context retention
- Ask a vague follow-up referring to the previous answer ("what about for B2B?").
- **Expect:** response addresses the follow-up in context, without re-explaining from scratch.

## 4. Ungrounded question
- Ask something clearly outside the corpus (e.g. an unrelated topic).
- **Expect:** response explicitly states the material isn't available — styled distinctly (muted,
  no citation chips), not a fabricated confident answer.

## 5. Ship 30/30 essay
- Switch mode to "Ship 30/30 essay", ask for an essay on a grounded topic.
- **Expect:** long-form structured output — hook opening, headings/bullets, a clear closing takeaway.
  Roughly ~1,250 words for a well-covered topic.

## 6. Artifact generation — Markdown
- Click "Export as Markdown" after a conversation.
- **Expect:** Artifact Viewer pane populates with rendered Markdown (headings/bullets render properly,
  not raw asterisks).

## 7. Artifact generation — HTML
- Click "Export as HTML".
- **Expect:** Artifact Viewer shows rendered HTML inside a framed area. Note below the viewer stating
  scripts are disabled. Open browser dev tools — confirm the iframe has `sandbox="allow-same-origin"`
  and no `allow-scripts`.

## 8. Provider unavailable (resilience)
- Stop Ollama (`killall ollama` or stop the service).
- Ask a new question.
- **Expect:** clear inline error, not a silent hang or crash; provider badge/health reflects the outage.
- Restart Ollama; confirm the app recovers without a page reload.

## 9. Database outage (resilience)
- Stop the `db` container (`docker compose stop db`).
- Hit `/health` directly.
- **Expect:** `status: degraded`, `database: down`, without the API process crashing.
- Restart `db`; confirm `/health` returns to `healthy`.

## 10. Responsive layout
- Resize the browser below ~1024px width.
- **Expect:** artifact pane behavior degrades gracefully per `docs/design.md` (drawer/hidden on
  narrow widths) rather than breaking the layout.

## 11. Accessibility spot-check
- Tab through the composer (mode select → input → send button) — confirm visible focus states.
- Confirm the chat thread region has `aria-live="polite"` (inspect DOM) so streaming/new messages are
  announced without interrupting a screen reader mid-sentence.
