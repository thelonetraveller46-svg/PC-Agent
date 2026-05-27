from sqlalchemy import Column, Integer, String, Date
from database import Base

class PCNRecord(Base):
    __tablename__ = "pcn_records"

    id = Column(Integer, primary_key=True, index=True)
    pcn_id = Column(String, unique=True, index=True, nullable=False)
    part_number = Column(String, index=True, nullable=False)
    manufacturer = Column(String)
    pcn_type = Column(String)  # Change, Discontinuance
    date_received = Column(Date)
    effective_date = Column(Date)
    description = Column(String)
    impact_area = Column(String)  # Firmware, Hardware, Both, None
    severity = Column(String)  # Critical, High, Medium, Low
    status = Column(String, default="Open")  # Open, In-Review, Resolved, Closed
    assigned_to = Column(String)
    resolution_notes = Column(String)
    alternative_part_number = Column(String)
