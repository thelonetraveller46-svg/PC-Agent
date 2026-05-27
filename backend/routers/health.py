"""
Extended Health Check Router
GET /api/health  -  returns deep system status
"""
from fastapi import APIRouter
from datetime import datetime, timezone
import httpx
import os

from backend.config import settings
from backend.database import AsyncSessionLocal
from sqlalchemy import text
from backend.agent.instances import knowledge_base

router = APIRouter(prefix="/api", tags=["health"])

_start_time = datetime.now(timezone.utc)


async def _check_db() -> dict:
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


async def _check_llm() -> dict:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{settings.OLLAMA_URL}/models")
        if r.status_code < 400:
            return {"status": "ok", "url": settings.OLLAMA_URL}
        return {"status": "degraded", "http_status": r.status_code}
    except Exception as e:
        return {"status": "unreachable", "detail": str(e)}


def _check_knowledge_base() -> dict:
    kb_path = settings.KNOWLEDGE_DB_PATH
    status = "ok"
    if not os.path.isdir(kb_path):
        status = "not_found"
    elif knowledge_base.is_indexing:
        status = "initializing"
    
    return {
        "status": status,
        "path": kb_path,
        "is_indexing": knowledge_base.is_indexing,
        "progress": knowledge_base.indexing_progress
    }


@router.get("/health")
async def health_check():
    """Extended health check — DB, LLM, and KB status."""
    uptime = (datetime.now(timezone.utc) - _start_time).total_seconds()

    db_status = await _check_db()
    llm_status = await _check_llm()
    kb_status = _check_knowledge_base()

    overall = "healthy"
    if db_status["status"] != "ok":
        overall = "degraded"
    if llm_status["status"] == "unreachable":
        overall = "degraded"

    return {
        "status": overall,
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "pilot_mode": settings.PILOT_MODE,
        "uptime_seconds": round(uptime, 1),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "subsystems": {
            "database": db_status,
            "llm": llm_status,
            "knowledge_base": kb_status,
        },
        "integrations": {
            "plm": settings.PLM_CONNECTOR,
            "erp": settings.ERP_CONNECTOR,
            "quality": settings.QUALITY_CONNECTOR,
            "mode": settings.INTEGRATION_MODE,
        },
    }
