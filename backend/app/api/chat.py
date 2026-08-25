import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.chat_agent import answer_question
from app.agents.artifact_agent import generate_artifact  # noqa: F401  (kept for future essay->artifact chaining)
from app.api.schemas import ChatRequest, ChatResponse
from app.core.config import get_settings
from app.core.llm import ProviderUnavailableError, get_llm_client
from app.db.models import Message
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.skills.ship_30_30 import generate_essay
from app.rag.retriever import retrieve

logger = logging.getLogger("lenny.chat")

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: AsyncSession = Depends(get_db)):
    session = (
        await db.execute(select(SessionModel).where(SessionModel.id == payload.session_id))
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "session_not_found", "message": f"No session with id {payload.session_id}"},
        )

    settings = get_settings()
    llm = get_llm_client(settings)

    # persist the user turn first so history is complete even if generation fails
    user_msg = Message(session_id=session.id, role="user", content=payload.message)
    db.add(user_msg)
    await db.flush()

    history_rows = (
        await db.execute(
            select(Message).where(Message.session_id == session.id).order_by(Message.created_at)
        )
    ).scalars().all()
    history = [
        {"role": m.role, "content": m.content} for m in history_rows if m.role in ("user", "assistant")
    ][-20:-1]  # exclude the just-added user turn, cap context window

    try:
        if payload.mode == "ship_30_30":
            chunks = await retrieve(db, payload.message, settings)
            text = await generate_essay(llm, payload.message, chunks)
            citations = [c.to_citation() for c in chunks]
            grounded = bool(chunks)
        else:
            result = await answer_question(db, llm, payload.message, history)
            text, citations, grounded = result.text, result.citations, result.grounded
    except ProviderUnavailableError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=503,
            detail={"code": "provider_unavailable", "message": str(exc)},
        ) from exc

    assistant_msg = Message(
        session_id=session.id,
        role="assistant",
        content=text,
        citations=citations,
        provider=llm.provider_name,
        model=llm.model_name,
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)

    return ChatResponse(message=assistant_msg, grounded=grounded)
