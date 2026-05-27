import asyncio
import os
import sys
from unittest.mock import MagicMock, AsyncMock
import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.agent.orchestrator import ProductCareOrchestrator
from backend.models import QueryRequest, Region, IntentType
from backend.database import init_db, AsyncSessionLocal, FieldIssueRequirementDB
from sqlalchemy import select

async def test_tracking_flow():
    print("\n--- Testing Request Tracking & Progress Analysis ---")
    
    # Initialize DB (creates the new table)
    await init_db()
    
    # Mock KnowledgeBase
    mock_kb = MagicMock()
    
    async with AsyncSessionLocal() as session:
        orchestrator = ProductCareOrchestrator(knowledge_base=mock_kb)
        
        # 1. Submit a Mock Request
        test_query = """
Request Type    : Enhancement
Region          : Asia Pacific
Product/Platform: ET300i
Description     : Request to add multi-language support to the control panel interface for better accessibility in the APAC region.
Reported By     : Mohan K / APAC Sales
Date Reported   : 27-03-2026
"""
        
        request = QueryRequest(
            query=test_query,
            region=Region.ASIA_PACIFIC
        )
        
        print("\nStep 1: Submitting new Enhancement request...")
        response = await orchestrator.process_query(request, session)
        print(f"Response Received (Intent: {response.intent})")
        
        # 2. Verify it's in the Database
        print("\nStep 2: Verifying database entry...")
        result = await session.execute(
            select(FieldIssueRequirementDB).where(FieldIssueRequirementDB.product == "ET300i")
        )
        entry = result.scalar_one_or_none()
        
        if entry:
            print(f"✅ SUCCESS: Found untracked request in DB. ID: {entry.request_id}, Assignee: {entry.assignee}")
        else:
            print("❌ FAILURE: Request not found in database.")
            
        # 3. Test Progress Summary View
        print("\nStep 3: Testing Progress Analysis view...")
        summary_request = QueryRequest(
            query="Show me the progress summary of all issues",
            region=Region.GLOBAL
        )
        
        summary_response = await orchestrator.process_query(summary_request, session)
        print("\n--- Summary Table ---")
        print(summary_response.answer)
        
        if "Progress Analysis" in summary_response.answer and "REQ-" in summary_response.answer:
            print("\n✅ SUCCESS: Progress summary generated correctly.")
        else:
            print("\n❌ FAILURE: Progress summary missing or incorrect.")

if __name__ == "__main__":
    asyncio.run(test_tracking_flow())
