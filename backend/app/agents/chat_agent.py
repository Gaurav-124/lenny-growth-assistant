from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.llm import LLMClient
from app.rag.retriever import RetrievedChunk, retrieve

CHAT_SYSTEM_PROMPT = """You are the Lenny Growth Assistant, answering product and growth questions
strictly from the provided transcript excerpts of Lenny's Podcast/Newsletter.

Rules:
- Only answer using the provided source excerpts. Do not use outside knowledge to fill gaps.
- If the excerpts do not contain enough to answer, say so plainly: explain what you don't have
  material for, rather than guessing.
- When you do answer, be concrete and reference which source(s) support each point.
- Keep answers conversational and concise unless the user asks for long-form content.
"""


class ChatAgentResult:
    def __init__(self, text: str, citations: list[dict], grounded: bool):
        self.text = text
        self.citations = citations
        self.grounded = grounded


def _build_context_block(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "(No relevant transcript excerpts were found for this question.)"
    return "\n\n---\n\n".join(f"[Source: {c.episode_title}]\n{c.content}" for c in chunks)


async def answer_question(
    db: AsyncSession,
    llm: LLMClient,
    question: str,
    history: list[dict],
) -> ChatAgentResult:
    chunks = await retrieve(db, question)
    context_block = _build_context_block(chunks)

    messages = [
        *history,
        {
            "role": "user",
            "content": f"Question: {question}\n\nRelevant transcript excerpts:\n{context_block}",
        },
    ]

    text = await llm.complete(CHAT_SYSTEM_PROMPT, messages)
    citations = [c.to_citation() for c in chunks]
    return ChatAgentResult(text=text, citations=citations, grounded=bool(chunks))
