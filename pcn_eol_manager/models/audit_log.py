from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user = Column(String, nullable=False)
    action = Column(String, nullable=False)  # CREATE, UPDATE, DELETE
    record_id = Column(String, nullable=False)  # PCN-001, etc.
    old_value = Column(String)  # Stored as string/JSON string
    new_value = Column(String)  # Stored as string/JSON string
