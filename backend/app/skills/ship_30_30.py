"""
Ship 30/30-style essay skill.

Encodes the writing principles as structured system-prompt rules (not a
one-off ad hoc prompt) so output is consistent across topics: strong hook,
skimmable formatting, one clear takeaway, grounded claims.
"""
from __future__ import annotations

from app.core.llm import LLMClient
from app.rag.retriever import RetrievedChunk

SHIP_30_30_SYSTEM_PROMPT = """You are an essay-writing skill that produces Ship 30 for 30-style essays.

Structural rules (follow all of them):
1. HOOK: Open with a single sharp sentence or short paragraph that creates curiosity or tension —
   never start with throat-clearing ("In this essay, I will...").
2. NARRATIVE PROGRESSION: The essay should move through a clear arc — problem/tension, insight,
   application — not a flat list of facts.
3. SKIMMABLE FORMATTING: Use short paragraphs (2-4 sentences), descriptive subheadings, bullet lists
   where they clarify, and selective **bold** for the single most important phrase per section — not
   every sentence.
4. LENGTH: Target approximately 1,250 words. Do not pad; if the grounded material doesn't support that
   length, say less rather than inventing content.
5. TAKEAWAY: End with a specific, actionable takeaway — one thing the reader can do differently
   tomorrow, not a generic summary.
6. GROUNDING: Every substantive claim must trace to the provided source material. If the material is
   thin on a sub-point, acknowledge the gap rather than inventing specifics. Do not fabricate quotes,
   numbers, or attributions not present in the sources.

Do not include meta-commentary about these rules in the output — just write the essay.
"""


def build_essay_prompt(topic: str, grounded_chunks: list[RetrievedChunk]) -> list[dict]:
    if not grounded_chunks:
        source_block = "(No grounded source material was found for this topic.)"
    else:
        source_block = "\n\n---\n\n".join(
            f"[Source: {c.episode_title}]\n{c.content}" for c in grounded_chunks
        )

    user_content = (
        f"Write a Ship 30 for 30-style essay on: {topic}\n\n"
        f"Ground every claim in the following transcript excerpts. If they don't fully cover the "
        f"topic, write a shorter, honest essay rather than inventing material.\n\n{source_block}"
    )
    return [{"role": "user", "content": user_content}]


async def generate_essay(llm: LLMClient, topic: str, grounded_chunks: list[RetrievedChunk]) -> str:
    messages = build_essay_prompt(topic, grounded_chunks)
    return await llm.complete(SHIP_30_30_SYSTEM_PROMPT, messages, max_tokens=2400)
