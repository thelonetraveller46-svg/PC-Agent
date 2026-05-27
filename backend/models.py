"""
Data models for Product Care Orchestrator Agent
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class Region(str, Enum):
    GLOBAL = "Global"
    NORTH_AMERICA = "North America"
    EUROPE = "Europe"
    ASIA_PACIFIC = "Asia Pacific"

class IntentType(str, Enum):
    PCN_EOL_ANALYSIS = "pcn_eol_analysis"
    COMPONENT_OBSOLESCENCE = "component_obsolescence"
    POWER_ELECTRONICS = "power_electronics"
    TEST_VERIFICATION = "test_verification"
    FIELD_FAILURE = "field_failure"
    SOFTWARE_VERSION = "software_version"
    ESAB_KNOWLEDGE = "esab_knowledge"
    FIELD_ISSUE_REQUIREMENT = "field_issue_requirement"
    DAILY_STANDUP = "daily_standup"
    GENERAL_PRODUCT_CARE = "general_product_care"

class QueryRequest(BaseModel):
    query: str = Field(..., description="User's question or request")
    region: Region = Field(default=Region.GLOBAL, description="Target region for the query")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")
    capability: Optional[str] = Field(default=None, description="Lock query to a specific capability (bypasses intent classification)")

class AgentResponse(BaseModel):
    query: str
    intent: IntentType
    answer: str
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score of the response")
    sources: List[str] = Field(default_factory=list, description="Data sources used")
    region: Region
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    owner: Optional[Dict[str, str]] = Field(default=None, description="Responsible engineer for this capability")
    metadata: Optional[Dict[str, Any]] = Field(default=None)

class PCNNotice(BaseModel):
    pcn_id: str
    title: str
    component_id: str
    component_name: str
    issue_date: datetime
    effective_date: datetime
    description: str
    affected_products: List[str]
    affected_regions: List[Region]
    impact_level: str  # Critical, High, Medium, Low
    recommended_action: str

class Component(BaseModel):
    component_id: str
    name: str
    category: str
    manufacturer: str
    lifecycle_status: str  # Active, NRND, Obsolete
    last_time_buy_date: Optional[datetime] = None
    alternates: List[str] = Field(default_factory=list)
    used_in_products: List[str] = Field(default_factory=list)

class FieldFailure(BaseModel):
    failure_id: str
    product_id: str
    component_id: Optional[str] = None
    region: Region
    failure_date: datetime
    description: str
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    is_repeat: bool = False

class TestCase(BaseModel):
    test_id: str
    name: str
    category: str  # Power, Thermal, EMC, Functional, etc.
    description: str
    applicable_products: List[str]
    duration_hours: float
    required_equipment: List[str]

class QueryHistory(BaseModel):
    id: Optional[int] = None
    query: str
    intent: IntentType
    region: Region
    response: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StandupRecord(BaseModel):
    id: Optional[int] = None
    user_name: str
    date: datetime
    yesterday_activity: str
    today_activity: str
    blockers: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
