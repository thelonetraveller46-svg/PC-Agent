from sqlalchemy import Column, Integer, String
from database import Base

class Component(Base):
    __tablename__ = "components"

    id = Column(Integer, primary_key=True, index=True)
    part_number = Column(String, unique=True, index=True, nullable=False)
    manufacturer = Column(String, nullable=False)
    description = Column(String)
    category = Column(String)  # MCU, MOSFET, capacitor, etc.
    datasheet_url = Column(String)
    current_lifecycle_status = Column(String, default="Active")  # Active, PCN, EOL, NRND
