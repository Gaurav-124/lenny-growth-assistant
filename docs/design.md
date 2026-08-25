# Design — The Lenny Growth Assistant

## Principles
- **Answer first, mechanism second.** The chat is the primary surface; provider/model info is a small
  visible badge, not a control panel.
- **Trust through traceability.** Every grounded answer shows its sources inline (episode + snippet),
  collapsible so it doesn't dominate the read.
- **Two panes, one flow.** Chat on the left, Artifact Viewer on the right — generating an artifact never
  navigates away from the conversation.
- **Honest failure states.** "I don't see this in the transcripts I have" is a first-class UI state,
  not an error — it's the model doing its job correctly.

## Information architecture
- **Left rail:** session list (new session, past sessions by title/date).
- **Center:** chat thread — user/assistant turns, inline citation chips per assistant message.
- **Right pane (Artifact Viewer):** appears when an artifact exists for the session; tabs for
  Markdown/HTML source vs. rendered preview; download/copy actions.
- **Top bar:** provider/model badge (e.g. "Ollama · llama3.1:8b" or "Anthropic · claude-sonnet"),
  session title, health indicator dot.

## Key interaction states
1. **Empty state** — new session, prompt suggestions ("Ask about pricing strategy", "Draft a Ship
   30/30 essay on onboarding").
2. **Loading/streaming** — assistant message streams token-by-token; citation chips appear once
   retrieval resolves, before generation completes if possible.
3. **Grounded answer** — message + citation chips (episode title, link/offset) below the text.
4. **Ungrounded/insufficient KB** — visually distinct (muted style, info icon) message explaining the
   material isn't available, with a suggestion to rephrase or broaden the question.
5. **Artifact generated** — right pane slides in; toast/inline confirmation in chat ("Essay drafted —
   view in the panel").
6. **Provider unavailable** — top bar badge turns to a warning state; chat input remains enabled but
   submitting shows a clear inline error (not a silent hang).
7. **Empty retrieval / DB down** — health banner at top of app; degrade to read-only session history
   if DB is briefly unavailable, rather than blanking the UI.

## Responsive behavior
- **Desktop (≥1024px):** two-pane layout (chat + artifact viewer side by side).
- **Tablet/narrow desktop:** artifact viewer becomes an overlay/drawer triggered from a chat action,
  rather than a fixed pane, to preserve chat readability.
- **Mobile:** single-column; artifact viewer is a full-screen route reachable via a "View artifact"
  button on the relevant message, with a back action to return to chat.

## Accessibility
- All interactive elements keyboard-reachable; visible focus states.
- Citation chips and provider badge use text + icon, not color alone, to convey state.
- Streaming text updates announced via an `aria-live="polite"` region so screen readers aren't
  interrupted mid-sentence.
- Sufficient contrast for muted/"ungrounded" message styling (not just a lighter gray on white).
- Artifact iframe has a descriptive `title` attribute for assistive tech.

## Visual direction
- Neutral, calm palette (avoid loud "AI product" gradients); one accent color reserved for the
  provider badge and primary actions.
- Monospace accents only for citations/source metadata, not body chat text, to keep the read casual
  and human.
