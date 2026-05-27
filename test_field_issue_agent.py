import asyncio
import os
import sys
from unittest.mock import MagicMock, AsyncMock

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.agent.orchestrator import ProductCareOrchestrator
from backend.models import QueryRequest, Region, IntentType

async def test_field_issue_routing():
    print("\n--- Testing Field Issue Routing & Processing ---")
    
    # Mock KnowledgeBase and Session
    mock_kb = MagicMock()
    mock_session = AsyncMock()
    
    orchestrator = ProductCareOrchestrator(knowledge_base=mock_kb)
    
    # Mock Input Request
    test_query = """
Request Type    : Field Issue
Region          : Europe
Product/Platform: Aristo
Description     : Intermittent control logic failure leading to unexpected shutdown during high-current operations. CAN protocol timeout errors detected.
Reported By     : Hans Schmidt / EU Service Team
Date Reported   : 25-03-2026
"""
    
    request = QueryRequest(
        query=test_query,
        region=Region.EUROPE
    )
    
    print(f"Sending Query:\n{test_query}")
    
    # Process Query
    response = await orchestrator.process_query(request, mock_session)
    
    with open("verify_output.txt", "w", encoding="utf-8") as f:
        f.write(f"Detected Intent: {response.intent}\n")
        f.write(f"Confidence: {response.confidence}\n")
        f.write("\n--- Answer ---\n")
        f.write(response.answer)
    
    print("\nResponse written to verify_output.txt")
    
    if response.intent == IntentType.FIELD_ISSUE_REQUIREMENT:
        print("\n✅ SUCCESS: Correct intent detected and processed.")
    else:
        print(f"\n❌ FAILURE: Expected FIELD_ISSUE_REQUIREMENT but got {response.intent}")

if __name__ == "__main__":
    asyncio.run(test_field_issue_routing())
