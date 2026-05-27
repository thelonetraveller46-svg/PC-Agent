"""
Configuration settings for Product Care Orchestrator Agent
"""
from pydantic_settings import BaseSettings
from typing import List, Dict, Optional

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "ESAB Global Product Care Orchestrator Agent"
    APP_VERSION: str = "2.0.0-pilot"
    DEBUG: bool = True
    PILOT_MODE: bool = True
    FEEDBACK_ENABLED: bool = True
    
    # Server
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
    ]
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/db/product_care.db"
    
    # Knowledge Base
    KNOWLEDGE_DB_PATH: str = "./data/knowledge_db"
    
    # Regions
    SUPPORTED_REGIONS: List[str] = ["Global", "North America", "Europe", "Asia Pacific"]
    
    # Capability Owners (for Email notifications)
    CAPABILITY_OWNERS: Dict[str, Dict[str, str]] = {
        "pcn_eol_analysis": {
            "name": "ilamparithi",
            "email": "ilamparithi.b@esab.co.in",
            "role": "PCN Coordinator"
        },
        "component_obsolescence": {
            "name": "David Chen",
            "email": "david.chen@productcare.com",
            "role": "Component Engineer"
        },
        "power_electronics": {
            "name": "Marcus Weber",
            "email": "marcus.weber@productcare.com",
            "role": "Power Electronics Lead"
        },
        "test_verification": {
            "name": "Elena Rodriguez",
            "email": "elena.rodriguez@productcare.com",
            "role": "V&V Manager"
        },
        "field_failure": {
            "name": "James Wilson",
            "email": "james.wilson@productcare.com",
            "role": "Quality Engineer"
        },
        "software_version": {
            "name": "Alex Thompson",
            "email": "alex.thompson@productcare.com",
            "role": "Software Release Manager"
        },
        "esab_knowledge": {
            "name": "ilamparithi",
            "email": "ilamparithi.b@esab.co.in",
            "role": "Chief Knowledge Officer"
        },
        "general_product_care": {
            "name": "Product Care Team",
            "email": "support@productcare.com",
            "role": "General Support"
        }
    }
    
    # LM Studio LLM Settings (Primary)
    OLLAMA_URL: str = "http://localhost:1234/v1"   # LM Studio default port
    OLLAMA_MODEL: str = "LFM2-24B-A2B"             # Liquid AI model loaded in LM Studio
    USE_LOCAL_LLM: bool = True
    LLM_TIMEOUT: float = 180.0                      # Seconds — 24B model needs more headroom

    # SMTP Email Settings
    SMTP_ENABLED: bool = False
    SMTP_HOST: str = "smtp.office365.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "productcare@esab.com"

    # Integration Layer
    # Set INTEGRATION_MODE=live to activate real connectors
    INTEGRATION_MODE: str = "mock"      # "mock" | "live"

    # PLM Connector
    PLM_CONNECTOR: str = "mock"         # "mock" | "teamcenter" | "windchill"
    PLM_URL: str = "https://plm.esab.com/api"
    PLM_TOKEN: str = ""

    # ERP Connector (SAP)
    ERP_CONNECTOR: str = "mock"         # "mock" | "sap"
    SAP_BASE_URL: str = "https://erp.esab.com/odata/v4"
    SAP_CLIENT: str = "100"
    SAP_USERNAME: str = ""
    SAP_PASSWORD: str = ""

    # Quality System Connector
    QUALITY_CONNECTOR: str = "mock"     # "mock" | "servicenow" | "jira"
    SERVICENOW_URL: str = "https://esab.service-now.com"
    SERVICENOW_USER: str = ""
    SERVICENOW_PASSWORD: str = ""
    JIRA_URL: str = "https://esab.atlassian.net"
    JIRA_TOKEN: str = ""
    JIRA_PROJECT: str = "PC"

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
