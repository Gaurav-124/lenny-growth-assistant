from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.llm import get_llm_client
from app.db.session import get_db

router = APIRouter(tags=["system"])


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    llm = get_llm_client(settings)

    db_ok = True
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    provider_ok = await llm.health()

    status = "healthy" if (db_ok and provider_ok) else "degraded"
    return {
        "status": status,
        "database": "up" if db_ok else "down",
        "llm_provider": llm.provider_name,
        "llm_model": llm.model_name,
        "llm_reachable": provider_ok,
    }


@router.get("/config")
async def config():
    settings = get_settings()
    llm = get_llm_client(settings)
    return {
        "app_name": settings.app_name,
        "environment": settings.environment,
        "llm_provider": llm.provider_name,
        "llm_model": llm.model_name,
        "embedding_provider": settings.embedding_provider,
    }
