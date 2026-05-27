from sqlalchemy import Column, Integer, String, Table, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

# Association table for many-to-many relationship between BOM and Component
bom_component_association = Table(
    'bom_components',
    Base.metadata,
    Column('bom_id', Integer, ForeignKey('boms.id')),
    Column('component_id', Integer, ForeignKey('components.id'))
)

class BOM(Base):
    __tablename__ = "boms"

    id = Column(Integer, primary_key=True, index=True)
    bom_id = Column(String, unique=True, index=True, nullable=False)
    product_name = Column(String, nullable=False)
    product_version = Column(String, nullable=False)
    
    components = relationship("Component", secondary=bom_component_association, backref="boms")
