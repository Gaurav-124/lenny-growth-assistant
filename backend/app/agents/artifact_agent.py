from __future__ import annotations

import re

import bleach

from app.core.llm import LLMClient

ARTIFACT_SYSTEM_PROMPT = """You convert a conversation into a standalone artifact for the user to
save or share.

Rules:
- If asked for Markdown: return clean, well-structured Markdown only (headings, lists, emphasis).
  No raw HTML.
- If asked for HTML: return a single self-contained HTML+CSS snippet (no <script> tags, no external
  resource loading, no event handler attributes like onclick). Inline <style> is fine.
- Do not invent facts not present in the conversation/source material provided to you.
- Output ONLY the artifact content — no commentary, no markdown code fences around it.
"""

# Defense-in-depth server-side sanitizer for HTML artifacts. The primary
# isolation boundary is the sandboxed iframe (no allow-scripts) on the
# frontend; this strips anything that shouldn't be there regardless.
_ALLOWED_TAGS = [
    "html", "head", "body", "style", "div", "span", "p", "h1", "h2", "h3", "h4",
    "ul", "ol", "li", "strong", "em", "b", "i", "a", "br", "hr", "table", "thead",
    "tbody", "tr", "th", "td", "blockquote", "code", "pre", "img",
]
_ALLOWED_ATTRS = {
    "*": ["class", "style", "id"],
    "a": ["href", "title"],
    "img": ["src", "alt", "width", "height"],
}


_SCRIPT_BLOCK_RE = re.compile(r"<script\b[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)


def sanitize_html(raw_html: str) -> str:
    # bleach's strip=True removes disallowed tags but keeps their inner text,
    # which would leave inert-but-visible script contents behind. Strip full
    # <script>...</script> blocks (including content) before the general pass.
    without_scripts = _SCRIPT_BLOCK_RE.sub("", raw_html)
    return bleach.clean(
        without_scripts,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRS,
        protocols=["https", "data"],
        strip=True,
        strip_comments=True,
    )


async def generate_artifact(
    llm: LLMClient, artifact_type: str, conversation_summary: str, instructions: str
) -> str:
    user_content = (
        f"Artifact type requested: {artifact_type}\n\n"
        f"Conversation context:\n{conversation_summary}\n\n"
        f"Instructions: {instructions}"
    )
    raw = await llm.complete(ARTIFACT_SYSTEM_PROMPT, [{"role": "user", "content": user_content}])

    if artifact_type == "html":
        return sanitize_html(raw)
    return raw  # markdown rendered safely client-side via a sanitizing renderer
