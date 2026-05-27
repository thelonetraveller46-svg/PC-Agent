"""
Email Router for technical notifications
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.utils.email_service import email_service
from typing import Optional

router = APIRouter(prefix="/api/mail", tags=["email"])

class EmailRequest(BaseModel):
    intent: str
    query: str
    answer: str
    region: str

@router.post("/send")
async def send_technical_email(request: EmailRequest):
    """
    Trigger an email notification to the capability owner
    """
    try:
        result = await email_service.send_notification(
            intent=request.intent,
            query=request.query,
            answer=request.answer,
            user_region=request.region
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
