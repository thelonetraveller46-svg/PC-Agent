"""
Shared instances for the agent
"""
from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.orchestrator import ProductCareOrchestrator

# Shared singleton instance
knowledge_base = KnowledgeBase()
orchestrator = ProductCareOrchestrator(knowledge_base)
