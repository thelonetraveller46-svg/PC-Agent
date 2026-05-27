"""
Database setup and session management
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean
from datetime import datetime
from backend.config import settings
import os

Base = declarative_base()

class QueryHistoryDB(Base):
    __tablename__ = "query_history"
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(Text, nullable=False)
    intent = Column(String(50), nullable=False)
    region = Column(String(50), nullable=False)
    response = Column(Text, nullable=False)
    confidence = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.utcnow)

class AuditLogDB(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user = Column(String(100), nullable=False, default="System")
    action = Column(String(100), nullable=False)  # e.g., "PCN_PROCESSED", "LOG_CREATED"
    record_id = Column(String(100), nullable=True)
    summary = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True)  # Store additional context as JSON string

class PCNDB(Base):
    __tablename__ = "pcn_notices"
    
    id = Column(Integer, primary_key=True, index=True)
    pcn_id = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    component_id = Column(String(50), nullable=False)
    component_name = Column(String(100), nullable=False)
    issue_date = Column(DateTime, nullable=False)
    effective_date = Column(DateTime, nullable=False)
    description = Column(Text, nullable=False)
    impact_level = Column(String(20), nullable=False)
    recommended_action = Column(Text, nullable=False)

class ComponentDB(Base):
    __tablename__ = "components"
    
    id = Column(Integer, primary_key=True, index=True)
    component_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)
    manufacturer = Column(String(100), nullable=False)
    lifecycle_status = Column(String(20), nullable=False)
    last_time_buy_date = Column(DateTime, nullable=True)

class FieldFailureDB(Base):
    __tablename__ = "field_failures"
    
    id = Column(Integer, primary_key=True, index=True)
    failure_id = Column(String(50), unique=True, nullable=False, index=True)
    product_id = Column(String(50), nullable=False)
    component_id = Column(String(50), nullable=True)
    region = Column(String(50), nullable=False)
    failure_date = Column(DateTime, nullable=False)
    description = Column(Text, nullable=False)
    root_cause = Column(Text, nullable=True)
    is_repeat = Column(Boolean, default=False)

class FieldIssueRequirementDB(Base):
    __tablename__ = "field_issue_requirements"
    
    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(String(50), unique=True, nullable=False, index=True)
    request_type = Column(String(50), nullable=False)
    region = Column(String(50), nullable=False)
    product = Column(String(100), nullable=False)
    priority = Column(String(20), nullable=False)
    reported_by = Column(String(100), nullable=False)
    date_reported = Column(DateTime, nullable=False)
    deadline = Column(DateTime, nullable=False)
    status = Column(String(20), default="Open")
    assignee = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    analysis = Column(Text, nullable=True)
    action_plan = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

class FeedbackDB(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), nullable=True)
    query = Column(Text, nullable=False)
    response_preview = Column(Text, nullable=True)
    intent = Column(String(50), nullable=True)
    rating = Column(Integer, nullable=False)           # 1–5 stars
    comment = Column(Text, nullable=True)
    user_name = Column(String(100), nullable=True, default="Anonymous")
    region = Column(String(50), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

class DailyStandupDB(Base):
    __tablename__ = "daily_standups"
    
    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String(100), nullable=False)
    date = Column(DateTime, nullable=False)
    yesterday_activity = Column(Text, nullable=False)
    today_activity = Column(Text, nullable=False)
    blockers = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

class ActionLogDB(Base):
    __tablename__ = "action_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_name = Column(String(100), nullable=False, index=True)
    task_description = Column(Text, nullable=False)
    target_date = Column(String(50), nullable=True)
    revised_date = Column(String(50), nullable=True)
    status = Column(String(50), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

# Create async session maker
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def init_db():
    """Initialize database tables"""
    # Ensure data directory exists
    os.makedirs("./data/db", exist_ok=True)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_session() -> AsyncSession:
    """Get database session"""
    async with AsyncSessionLocal() as session:
        yield session
