import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.artifact_agent import generate_artifact
from app.api.schemas import ArtifactCreateRequest, ArtifactResponse
from app.core.config import get_settings
from app.core.llm import ProviderUnavailableError, get_llm_client
from app.db.models import Artifact, Message
from app.db.session import get_db

router = APIRouter(prefix="/artifacts", tags=["artifacts"])


@router.post("", response_model=ArtifactResponse, status_code=201)
async def create_artifact(payload: ArtifactCreateRequest, db: AsyncSession = Depends(get_db)):
    history_rows = (
        await db.execute(
            select(Message)
            .where(Message.session_id == payload.session_id)
            .order_by(Message.created_at)
        )
    ).scalars().all()
    if not history_rows:
        raise HTTPException(
            status_code=400,
            detail={"code": "empty_session", "message": "Session has no conversation to base an artifact on."},
        )

    summary = "\n".join(f"{m.role}: {m.content}" for m in history_rows[-10:])
    llm = get_llm_client(get_settings())

    try:
        content = await generate_artifact(llm, payload.type, summary, payload.instructions)
    except ProviderUnavailableError as exc:
        raise HTTPException(
            status_code=503, detail={"code": "provider_unavailable", "message": str(exc)}
        ) from exc

    artifact = Artifact(
        session_id=payload.session_id, type=payload.type, title=payload.title, content=content
    )
    db.add(artifact)
    await db.commit()
    await db.refresh(artifact)
    return artifact


@router.get("/{artifact_id}", response_model=ArtifactResponse)
async def get_artifact(artifact_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    artifact = (
        await db.execute(select(Artifact).where(Artifact.id == artifact_id))
    ).scalar_one_or_none()
    if artifact is None:
        raise HTTPException(
            status_code=404, detail={"code": "artifact_not_found", "message": "Artifact not found"}
        )
    return artifact
