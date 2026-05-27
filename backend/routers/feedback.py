"""
Feedback Router
POST /api/feedback        - submit a star rating + optional comment
GET  /api/feedback/summary - aggregated stats for the Feedback tab
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
from datetime import datetime

from backend.database import get_session, FeedbackDB
from backend.config import settings

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


# ─── Schemas ─────────────────────────────────────────────────────────────────

class FeedbackRequest(BaseModel):
    session_id: Optional[str] = None
    query: str
    response_preview: Optional[str] = None
    intent: Optional[str] = None
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None
    user_name: Optional[str] = "Anonymous"
    region: Optional[str] = "Global"


class FeedbackResponse(BaseModel):
    id: int
    message: str


class FeedbackSummary(BaseModel):
    total_responses: int
    avg_rating: float
    rating_distribution: dict   # {"1": n, "2": n, ...}
    low_rated_intents: List[dict]
    recent_comments: List[dict]


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.post("", response_model=FeedbackResponse)
async def submit_feedback(
    payload: FeedbackRequest,
    session: AsyncSession = Depends(get_session)
):
    """Record user rating for an AI response."""
    if not settings.FEEDBACK_ENABLED:
        return FeedbackResponse(id=0, message="Feedback disabled in this environment.")

    row = FeedbackDB(
        session_id=payload.session_id,
        query=payload.query,
        response_preview=(payload.response_preview or "")[:500],
        intent=payload.intent,
        rating=payload.rating,
        comment=payload.comment,
        user_name=payload.user_name or "Anonymous",
        region=payload.region or "Global",
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return FeedbackResponse(id=row.id, message="Thank you for your feedback!")


@router.get("/summary", response_model=FeedbackSummary)
async def get_feedback_summary(session: AsyncSession = Depends(get_session)):
    """Aggregated feedback statistics for the Feedback Report tab."""

    # Total count & average rating
    result = await session.execute(
        select(func.count(FeedbackDB.id), func.avg(FeedbackDB.rating))
    )
    total, avg = result.one()
    total = total or 0
    avg = round(float(avg or 0), 2)

    # Rating distribution (1–5)
    dist = {}
    for star in range(1, 6):
        r = await session.execute(
            select(func.count(FeedbackDB.id)).where(FeedbackDB.rating == star)
        )
        dist[str(star)] = r.scalar() or 0

    # Low-rated intents (avg rating < 3)
    low_result = await session.execute(
        select(FeedbackDB.intent, func.avg(FeedbackDB.rating).label("avg_r"), func.count(FeedbackDB.id).label("cnt"))
        .group_by(FeedbackDB.intent)
        .having(func.avg(FeedbackDB.rating) < 3)
        .order_by(func.avg(FeedbackDB.rating))
        .limit(5)
    )
    low_intents = [
        {"intent": r.intent or "unknown", "avg_rating": round(float(r.avg_r), 2), "count": r.cnt}
        for r in low_result.all()
    ]

    # Recent comments
    comments_result = await session.execute(
        select(FeedbackDB).where(FeedbackDB.comment != None).order_by(FeedbackDB.timestamp.desc()).limit(10)
    )
    recent_comments = [
        {
            "id": r.id,
            "rating": r.rating,
            "comment": r.comment,
            "intent": r.intent,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
        }
        for r in comments_result.scalars().all()
    ]

    return FeedbackSummary(
        total_responses=total,
        avg_rating=avg,
        rating_distribution=dist,
        low_rated_intents=low_intents,
        recent_comments=recent_comments,
    )
