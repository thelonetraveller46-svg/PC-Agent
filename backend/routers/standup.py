from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, cast, Date
from datetime import datetime, date
from typing import List, Optional
from backend.database import get_session, DailyStandupDB
from backend.models import StandupRecord
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/standup",
    tags=["standup"]
)

# Centralized list of team members
TEAM_MEMBERS = [
    {"name": "Ilamparithi B", "email": "ilamparithi.b@esab.co.in", "role": "Software / AI Owner"},
    {"name": "Suresh K", "email": "suresh.k@esab.co.in", "role": "Team Leader"},
    {"name": "Gurumoorthy", "email": "gurumoorthy@esab.co.in", "role": "Electrical"},
    {"name": "Suresh", "email": "suresh@esab.co.in", "role": "Mechanical"},
    {"name": "Neetish", "email": "neetish@esab.co.in", "role": "Production"},
    {"name": "Sridevi", "email": "sridevi@esab.co.in", "role": "Components"},
    {"name": "Avinash", "email": "avinash@esab.co.in", "role": "EMI/EMC"}
]

class StandupCreate(BaseModel):
    user_name: str
    yesterday_activity: str
    today_activity: str
    blockers: Optional[str] = None

class MemberStatus(BaseModel):
    name: str
    email: str
    role: str
    submitted: bool
    yesterday_activity: Optional[str] = None
    today_activity: Optional[str] = None
    blockers: Optional[str] = None

class StandupStatusResponse(BaseModel):
    date: str
    completion_rate: float
    total_members: int
    submitted_count: int
    members: List[MemberStatus]

class RemindRequest(BaseModel):
    member_names: List[str]
    filter_date: Optional[date] = None

@router.get("", response_model=List[StandupRecord])
async def get_standups(
    filter_date: Optional[date] = None,
    session: AsyncSession = Depends(get_session)
):
    """Get standup activities filtered by date, or latest 50 if no date provided"""
    try:
        if filter_date is None:
            stmt = select(DailyStandupDB).order_by(DailyStandupDB.timestamp.desc()).limit(50)
        else:
            # Use a range query which works correctly across all dialects including SQLite
            start_date = datetime.combine(filter_date, datetime.min.time())
            end_date = datetime.combine(filter_date, datetime.max.time())
            stmt = select(DailyStandupDB).where(
                DailyStandupDB.date >= start_date,
                DailyStandupDB.date <= end_date
            ).order_by(DailyStandupDB.timestamp.desc())
        
        result = await session.execute(stmt)
        standups = result.scalars().all()
        
        return [
            StandupRecord(
                id=s.id,
                user_name=s.user_name,
                date=s.date,
                yesterday_activity=s.yesterday_activity,
                today_activity=s.today_activity,
                blockers=s.blockers,
                timestamp=s.timestamp
            ) for s in standups
        ]
    except Exception as e:
        logger.error(f"Failed to fetch standups: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch standup records")

@router.get("/status", response_model=StandupStatusResponse)
async def get_standup_status(
    filter_date: Optional[date] = None,
    session: AsyncSession = Depends(get_session)
):
    """Get daily submission status for all configured team members"""
    try:
        if filter_date is None:
            filter_date = datetime.utcnow().date()
        
        start_date = datetime.combine(filter_date, datetime.min.time())
        end_date = datetime.combine(filter_date, datetime.max.time())
        
        stmt = select(DailyStandupDB).where(
            DailyStandupDB.date >= start_date,
            DailyStandupDB.date <= end_date
        )
        result = await session.execute(stmt)
        records = result.scalars().all()
        
        # Map of submitted standups
        submitted_map = {}
        for r in records:
            submitted_map[r.user_name.lower().strip()] = r
            
        members_status = []
        submitted_count = 0
        for tm in TEAM_MEMBERS:
            name_lower = tm["name"].lower().strip()
            # Search for a matching record using substring or full matches
            matched_record = None
            for key, rec in submitted_map.items():
                if name_lower in key or key in name_lower:
                    matched_record = rec
                    break
            
            if matched_record:
                submitted_count += 1
                members_status.append(MemberStatus(
                    name=tm["name"],
                    email=tm["email"],
                    role=tm["role"],
                    submitted=True,
                    yesterday_activity=matched_record.yesterday_activity,
                    today_activity=matched_record.today_activity,
                    blockers=matched_record.blockers
                ))
            else:
                members_status.append(MemberStatus(
                    name=tm["name"],
                    email=tm["email"],
                    role=tm["role"],
                    submitted=False
                ))
                
        completion_rate = (submitted_count / len(TEAM_MEMBERS)) * 100 if TEAM_MEMBERS else 0
        
        return StandupStatusResponse(
            date=str(filter_date),
            completion_rate=round(completion_rate, 1),
            total_members=len(TEAM_MEMBERS),
            submitted_count=submitted_count,
            members=members_status
        )
    except Exception as e:
        logger.error(f"Failed to fetch standup status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch standup status")

@router.post("/remind")
async def remind_members(
    request: RemindRequest,
    session: AsyncSession = Depends(get_session)
):
    """Simulate sending email reminders to team members who haven't completed their standup"""
    try:
        target_date = request.filter_date or datetime.utcnow().date()
        email_log_path = "./data/email_logs.txt"
        import os
        os.makedirs("./data", exist_ok=True)
        
        notified = []
        for name in request.member_names:
            member_info = None
            for tm in TEAM_MEMBERS:
                if tm["name"].lower().strip() == name.lower().strip():
                    member_info = tm
                    break
            
            if not member_info:
                continue
                
            subject = f"REMINDER: Log your Daily Standup - {target_date}"
            body = f"""Hello {member_info['name']},

This is a reminder from the ESAB Global Product Care Orchestrator to log your daily standup update for {target_date}.

Please log your yesterday's activities, today's focus, and blockers using the Daily Standup form or directly through the chat.

Regards,
ESAB Global Product Care Team
"""
            with open(email_log_path, "a", encoding="utf-8") as f:
                f.write(f"\n{'='*50}\n")
                f.write(f"TO: {member_info['email']} ({member_info['role']})\n")
                f.write(f"SUBJECT: {subject}\n")
                f.write(f"BODY:\n{body}\n")
                f.write(f"{'='*50}\n")
                
            notified.append(member_info["name"])
            
        logger.info(f"📧 Standup reminder emails simulated for: {', '.join(notified)}")
        return {"status": "success", "notified": notified, "message": f"Reminders sent successfully to {len(notified)} members"}
    except Exception as e:
        logger.error(f"Failed to remind members: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("", response_model=StandupRecord)
async def create_standup(
    request: StandupCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create a new standup record manually (e.g. from UI form)"""
    try:
        new_standup = DailyStandupDB(
            user_name=request.user_name,
            date=datetime.utcnow().date(),
            yesterday_activity=request.yesterday_activity,
            today_activity=request.today_activity,
            blockers=request.blockers
        )
        session.add(new_standup)
        await session.commit()
        await session.refresh(new_standup)
        
        return StandupRecord(
            id=new_standup.id,
            user_name=new_standup.user_name,
            date=new_standup.date,
            yesterday_activity=new_standup.yesterday_activity,
            today_activity=new_standup.today_activity,
            blockers=new_standup.blockers,
            timestamp=new_standup.timestamp
        )
    except Exception as e:
        logger.error(f"Failed to create standup: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create standup record")
