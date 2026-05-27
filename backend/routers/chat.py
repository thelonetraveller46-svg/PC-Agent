"""
Chat API router
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_session, QueryHistoryDB
from backend.models import QueryRequest, AgentResponse
from backend.agent.instances import orchestrator, knowledge_base
from typing import List
import json

router = APIRouter(prefix="/api", tags=["chat"])

# Routers use the shared instances from backend.agent.instances

@router.post("/chat", response_model=AgentResponse)
async def process_chat_query(
    request: QueryRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    Process a chat query and return agent response
    """
    try:
        # Process query through orchestrator
        response = await orchestrator.process_query(request, session)
        
        # Store in query history
        history_entry = QueryHistoryDB(
            query=request.query,
            intent=response.intent.value,
            region=request.region.value,
            response=response.answer,
            confidence=response.confidence
        )
        session.add(history_entry)
        await session.commit()
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@router.get("/history", response_model=List[dict])
async def get_query_history(
    limit: int = 20,
    session: AsyncSession = Depends(get_session)
):
    """
    Get query history
    """
    from sqlalchemy import select
    
    result = await session.execute(
        select(QueryHistoryDB).order_by(QueryHistoryDB.timestamp.desc()).limit(limit)
    )
    history = result.scalars().all()
    
    return [
        {
            "id": h.id,
            "query": h.query,
            "intent": h.intent,
            "region": h.region,
            "response": h.response,
            "timestamp": h.timestamp.isoformat()
        }
        for h in history
    ]

@router.get("/stats")
async def get_stats(session: AsyncSession = Depends(get_session)):
    """
    Get dashboard statistics
    """
    from sqlalchemy import select, func
    from backend.database import PCNDB, ComponentDB, FieldFailureDB
    
    # Count PCNs by impact level
    pcn_result = await session.execute(
        select(func.count(PCNDB.id))
    )
    total_pcns = pcn_result.scalar() or 0
    
    # Count high impact PCNs
    high_impact_result = await session.execute(
        select(func.count(PCNDB.id)).where(PCNDB.impact_level == "High")
    )
    high_impact_pcns = high_impact_result.scalar() or 0
    
    # Count obsolete/NRND components
    obsolete_result = await session.execute(
        select(func.count(ComponentDB.id)).where(
            ComponentDB.lifecycle_status.in_(["Obsolete", "NRND"])
        )
    )
    critical_components = obsolete_result.scalar() or 0
    
    # Count repeat failures
    repeat_result = await session.execute(
        select(func.count(FieldFailureDB.id)).where(FieldFailureDB.is_repeat == True)
    )
    repeat_failures = repeat_result.scalar() or 0
    
    # Count total queries
    query_result = await session.execute(
        select(func.count(QueryHistoryDB.id))
    )
    total_queries = query_result.scalar() or 0
    
    # NEW: Categorized data for Phase 4 Charts
    
    # 1. PCN by Impact
    pcn_impact_res = await session.execute(
        select(PCNDB.impact_level, func.count(PCNDB.id)).group_by(PCNDB.impact_level)
    )
    pcn_by_impact = {r[0]: r[1] for r in pcn_impact_res.all()}
    
    # 2. Component Status
    comp_status_res = await session.execute(
        select(ComponentDB.lifecycle_status, func.count(ComponentDB.id)).group_by(ComponentDB.lifecycle_status)
    )
    comp_status_dist = {r[0]: r[1] for r in comp_status_res.all()}
    
    # 3. Monthly Failure Trends (Simulated/Calculated)
    from datetime import datetime, timedelta
    six_months_ago = datetime.utcnow() - timedelta(days=180)
    failure_trend_res = await session.execute(
        select(func.strftime('%Y-%m', FieldFailureDB.failure_date), func.count(FieldFailureDB.id))
        .where(FieldFailureDB.failure_date >= six_months_ago)
        .group_by(func.strftime('%Y-%m', FieldFailureDB.failure_date))
    )
    failure_trends = {r[0]: r[1] for r in failure_trend_res.all()}

    return {
        "pending_pcns": total_pcns,
        "high_impact_pcns": high_impact_pcns,
        "critical_components": critical_components,
        "repeat_failures": repeat_failures,
        "total_queries": total_queries,
        "charts": {
            "pcn_impact": pcn_by_impact,
            "component_status": comp_status_dist,
            "failure_trends": failure_trends
        }
    }

@router.get("/activities", response_model=List[dict])
async def get_recent_activities(
    limit: int = 10,
    session: AsyncSession = Depends(get_session)
):
    """
    Get recent system activities from audit log
    """
    from sqlalchemy import select
    from backend.database import AuditLogDB
    
    result = await session.execute(
        select(AuditLogDB).order_by(AuditLogDB.timestamp.desc()).limit(limit)
    )
    activities = result.scalars().all()
    
    return [
        {
            "id": a.id,
            "timestamp": a.timestamp.isoformat(),
            "user": a.user,
            "action": a.action,
            "record_id": a.record_id,
            "summary": a.summary,
            "metadata": json.loads(a.metadata_json) if a.metadata_json else {}
        }
        for a in activities
    ]

@router.get("/capability/{capability_id}/info")
async def get_capability_info(
    capability_id: str,
    session: AsyncSession = Depends(get_session)
):
    """
    Get capability-specific info for the scoped welcome panel
    """
    from sqlalchemy import select, func
    from backend.database import PCNDB, ComponentDB, FieldFailureDB
    from backend.config import settings

    # Capability metadata definitions
    capability_metadata = {
        "pcn_eol_analysis": {
            "name": "PCN/EOL Analysis",
            "icon": "📋",
            "description": "Analyze Product Change Notices and End-of-Life impacts. Get status updates, impact assessments, and recommended actions for PCN notices affecting your products.",
            "suggested_queries": [
                "Show all pending PCN notices",
                "What is the impact of PCN-12345?",
                "List high impact PCN notices",
                "What PCN actions are due this month?",
                "Show PCN status summary"
            ],
            "status_fields": ["Active PCNs", "High Impact", "Regions Affected"],
            "guidance": "Ask about specific PCN IDs, request impact summaries, or check which products are affected by recent notices."
        },
        "component_obsolescence": {
            "name": "Component Obsolescence",
            "icon": "🔧",
            "description": "Track component lifecycle status, find approved alternates, and plan for last-time-buy decisions. Monitor NRND and obsolete components across your product lines.",
            "suggested_queries": [
                "Show me obsolete components",
                "What components are NRND?",
                "Find alternates for COMP-001",
                "Which products use obsolete parts?",
                "Last time buy schedule"
            ],
            "status_fields": ["Obsolete Parts", "NRND Parts", "Alternates Available"],
            "guidance": "Query by component ID, check lifecycle statuses, or find approved replacement parts."
        },
        "power_electronics": {
            "name": "Power Electronics",
            "icon": "⚡",
            "description": "Get sustenance guidance for power electronics — IGBTs, MOSFETs, gate drivers, inverters, and rectifiers. Technical support for power stage design and component selection.",
            "suggested_queries": [
                "IGBT module sustenance guidance",
                "Power stage design review checklist",
                "MOSFET replacement recommendations",
                "Gate driver compatibility check",
                "Inverter thermal management"
            ],
            "status_fields": ["Active Designs", "Under Review", "Critical Issues"],
            "guidance": "Ask about specific power components, get sustenance guidance, or request design review information."
        },
        "test_verification": {
            "name": "Test & Verification",
            "icon": "🧪",
            "description": "Determine test scope and requirements for product changes. Get test plans, certification requirements, and validation procedures.",
            "suggested_queries": [
                "What tests are required for a component change?",
                "Show test scope for PCN-12345",
                "EMC certification requirements",
                "Thermal test procedures",
                "Test plan template for power module change"
            ],
            "status_fields": ["Pending Tests", "Certifications Due", "Test Coverage"],
            "guidance": "Ask about test requirements for specific changes, certification needs, or validation procedures."
        },
        "field_failure": {
            "name": "Field Failures",
            "icon": "📊",
            "description": "Analyze field failure data, identify repeat failures, track warranty issues, and perform root cause analysis. Monitor failure trends across regions and products.",
            "suggested_queries": [
                "Show repeat failures",
                "Field failure trends this quarter",
                "Root cause analysis for FAIL-001",
                "Warranty returns by region",
                "Top 5 failure modes"
            ],
            "status_fields": ["Total Failures", "Repeat Failures", "Open RMAs"],
            "guidance": "Query failure IDs, check regional trends, or request root cause analysis for specific failure modes."
        },
        "software_version": {
            "name": "Software Versions",
            "icon": "💿",
            "description": "Track production vs customer software deployments, manage upgrade recommendations, and monitor software release status across product lines.",
            "suggested_queries": [
                "What software is in production?",
                "Show customer software versions",
                "Software upgrade recommendations",
                "Version mismatch report",
                "Latest firmware releases"
            ],
            "status_fields": ["Production Versions", "Customer Versions", "Pending Upgrades"],
            "guidance": "Check software versions, compare production vs field deployments, or get upgrade recommendations."
        },
        "esab_knowledge": {
            "name": "ESAB Knowledge Base",
            "icon": "📚",
            "description": "Search ESAB product documentation, technical manuals, and specifications. Get precise answers from welding process guides, machine parameters, and configuration references.",
            "suggested_queries": [
                "Tell me about Savage A40 helmet specs",
                "How does crater fill work?",
                "Aristo U82 wire feed settings",
                "MIG welding parameter guide",
                "Error code troubleshooting"
            ],
            "status_fields": ["Documents Indexed", "Knowledge Topics", "Last Updated"],
            "guidance": "Ask about specific products, welding processes, machine settings, or troubleshooting procedures."
        }
    }

    if capability_id not in capability_metadata:
        raise HTTPException(status_code=404, detail=f"Unknown capability: {capability_id}")

    info = capability_metadata[capability_id]

    # Fetch live stats relevant to the capability
    stats = {}
    try:
        if capability_id == "pcn_eol_analysis":
            total = await session.execute(select(func.count(PCNDB.id)))
            high = await session.execute(select(func.count(PCNDB.id)).where(PCNDB.impact_level == "High"))
            stats = {"Active PCNs": total.scalar() or 0, "High Impact": high.scalar() or 0}
        elif capability_id == "component_obsolescence":
            obs = await session.execute(select(func.count(ComponentDB.id)).where(ComponentDB.lifecycle_status == "Obsolete"))
            nrnd = await session.execute(select(func.count(ComponentDB.id)).where(ComponentDB.lifecycle_status == "NRND"))
            stats = {"Obsolete Parts": obs.scalar() or 0, "NRND Parts": nrnd.scalar() or 0}
        elif capability_id == "field_failure":
            total = await session.execute(select(func.count(FieldFailureDB.id)))
            repeat = await session.execute(select(func.count(FieldFailureDB.id)).where(FieldFailureDB.is_repeat == True))
            stats = {"Total Failures": total.scalar() or 0, "Repeat Failures": repeat.scalar() or 0}
        elif capability_id == "software_version":
            queries = await session.execute(
                select(func.count(QueryHistoryDB.id)).where(QueryHistoryDB.intent == "software_version")
            )
            stats = {"Related Queries": queries.scalar() or 0}
    except Exception:
        pass  # Stats are best-effort

    # Get owner info
    owner = settings.CAPABILITY_OWNERS.get(capability_id, settings.CAPABILITY_OWNERS["general_product_care"])

    return {
        **info,
        "id": capability_id,
        "stats": stats,
        "owner": owner
    }

@router.get("/capability/{capability_id}/briefing")
async def get_capability_briefing(
    capability_id: str,
    session: AsyncSession = Depends(get_session)
):
    """
    Get an AI-generated proactive briefing summary for the specified capability tab.
    """
    from backend.models import IntentType
    from backend.agent.orchestrator import ProductCareOrchestrator
    from backend.agent.knowledge_base import KnowledgeBase
    
    # Simple direct mapping equivalent to orchestrator intent conversion
    try:
        intent = IntentType(capability_id)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown capability intent: {capability_id}")
    
    # We use the globally initialized orchestrator to find the mapped capability
    cap_instance = orchestrator.capabilities.get(intent)
    
    if cap_instance and hasattr(cap_instance, "generate_briefing"):
        briefing = await cap_instance.generate_briefing(session)
    else:
        # Generic fallback
        briefing = "Welcome to this workspace. Everything looks to be running normally. How can I assist you with your queries today?"
        
    return {"briefing": briefing}

