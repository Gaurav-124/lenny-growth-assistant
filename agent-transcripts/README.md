# Agent Transcripts

This folder holds logs of the AI-assisted development sessions used to build this project, as required
by the assignment ("include coding-agent transcripts/logs, including failed attempts and how you
corrected them").

## What's here

- `session-01-scaffold-and-backend.md` — initial scaffolding, PRD/architecture/design drafting, and
  backend implementation (config, models, RAG, agents, API routes).
- Notable corrected mistakes from this session:
  1. **tiktoken network dependency**: the chunking module initially used `tiktoken.get_encoding()`,
     which fetches its BPE file from a remote blob store on first use. This failed in a
     network-restricted environment and would be a fragile dependency for any evaluator behind a
     firewall. Corrected by replacing it with a lightweight chars/4 token-count heuristic — accurate
     enough for chunk-sizing, with zero network dependency.
  2. **HTML sanitizer left script content visible**: `bleach.clean(..., strip=True)` removes
     disallowed tags but keeps their inner text, so `<script>alert(1)</script>` was reduced to a
     harmless-but-sloppy inert text node instead of being fully removed. Caught by a unit test
     (`test_sanitize_html_strips_script_tags`), corrected by pre-stripping full `<script>...</script>`
     blocks via regex before the general bleach pass.
  3. **Anthropic cost constraint**: to avoid incurring real API charges during development, the cloud
     provider path was verified with a mocked Anthropic SDK client in `test_llm_routing.py` rather than
     live calls. This is documented as a deliberate trade-off in `docs/PRD.md`, not an oversight.

## Redaction note

No API keys, tokens, or personal data appear in these logs — all example keys used in testing were
placeholder/fake values (e.g. `fake-key-for-test`).
