"""
Aftermarket & Field Failure Analysis Capability
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.database import FieldFailureDB
from typing import Dict, List

class AftermarketCapability:
    """Handle field failure analysis and aftermarket queries"""
    
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """Process aftermarket and field failure queries"""
        
        # Search knowledge base
        kb_results = knowledge_base.get_capability_context(query, entities, max_results=2)
        
        query_lower = query.lower()
        
        # 1. Is it a template submission?
        template_keywords = ["issue description", "product / platform", "error code", "fault id", "electrical parameters", "input voltage", "failure frequency", "impact level", "severe damage"]
        matches = sum(1 for kw in template_keywords if kw in query_lower)
        
        if matches >= 3:
            return await self._process_filled_template(query, region, session, knowledge_base)
            
        # 2. Is it a request to report a failure?
        report_keywords = ["have a field failure", "reporting a fault", "report a failure", "machine issue", "broken", "not working", "faulty"]
        if any(kw in query_lower for kw in report_keywords):
            return self._get_failure_template()
        
        # Check for specific failure analysis
        if any(word in query_lower for word in ['repeat', 'repeat failure', 'recurring']):
            return await self._analyze_repeat_failures(region, session, kb_results)
        elif any(word in query_lower for word in ['trend', 'trending', 'pattern']):
            return await self._analyze_failure_trends(region, session, kb_results)
        elif entities.get('failure_ids'):
            return await self._analyze_specific_failure(entities['failure_ids'][0], session, kb_results)
        else:
            return await self._general_field_failure_guidance(region, session, kb_results)

    def _get_failure_template(self) -> str:
        return """
📋 **FIELD FAILURE REPORT TEMPLATE**

Please provide the following details so I can assist with the analysis:

**Issue Description** — Describe the observed symptom or problem in detail
**Product / Platform** — Which product or machine is affected?
**Error Code / Fault ID** — Error code as shown on the machine panel or log
**Electrical Parameters** — Measured values at the time of fault (current, voltage, temperature, duty cycle)
**Input Voltage Used** — Actual input supply voltage at the installation site
**Failure Frequency** — How often does the error occur? (Once / Intermittent / Daily / Continuous)
**Impact Level** — Low / Medium / High / Critical — how severely is the operation affected?
**Severe Damage Observed?** — Is there any physical damage such as burn marks, melting, smoke, or component failure?
"""

    async def _process_filled_template(self, query: str, region: Region, session: AsyncSession, knowledge_base) -> str:
        from backend.utils.ollama_service import ollama_service
        
        historical_tickets = knowledge_base.search_field_failures(query, n_results=4)
        kb_context = knowledge_base.get_capability_context(query, {}, max_results=3)
        
        context_str = "--- HISTORICAL FIELD FAILURES ---\n"
        for t in historical_tickets:
            context_str += f"{t['formatted_text']}\n\n"
            
        context_str += "--- KNOWLEDGE BASE GUIDANCE ---\n"
        for kb in kb_context:
            context_str += f"{kb['formatted_text']}\n\n"

        system_prompt = (
            "You are an expert ESAB Field Service Engineer and Root Cause Analyst. "
            "The user has submitted a Field Failure Report. Analyze the details provided alongside the historical cases and knowledge base context.\n\n"
            "Return a structured analysis exactly in this format. Use Markdown tables where appropriate.\n\n"
            "### 🔍 Failure Analysis Summary\n"
            "(Brief 1-2 sentence summary of the reported issue)\n\n"
            "### 📚 Matched Historical Cases\n"
            "(Present a clear Markdown table of similar historical cases with columns: 'Historical Case', 'Symptoms', 'Relevance/Similarity'. If none, state no exact matches found.)\n\n"
            "### 🧠 Probable Root Cause\n"
            "(Your detailed hypothesis based on the symptoms and historical data)\n\n"
            "### 🛠️ Recommended Corrective Actions\n"
            "(Step-by-step next actions, referencing specific checks or tools if applicable)\n\n"
            "### 🚨 Escalation Status\n"
            "(If the user reported 'Critical' impact or 'Severe Damage' (like smoke, fire, melting), output an Escalation Flag in BOLD RED using GitHub Alert syntax like > [!CAUTION]. Otherwise, state standard priority.)\n\n"
            "### 📧 Draft Escalation Email\n"
            "(Draft a professional email to the 'Product Engineering Team' summarizing the failure, impact, root cause hypothesis, and required next steps. Format it clearly with a Subject line, ready to be copy-pasted and sent.)"
        )
        
        user_prompt = f"USER'S REPORT:\n{query}\n\nCONTEXT:\n{context_str}\n\nProvide the structured analysis."
        
        analysis = await ollama_service.generate_response(user_prompt, system_prompt)
        
        if not analysis:
            return "⚠️ I received your report, but I encountered an error generating the analysis. Please escalate manually."
            
        return analysis.strip()

    async def generate_briefing(self, session: AsyncSession) -> str:
        """Generate a proactive briefing for the Field Failures workspace"""
        from backend.utils.ollama_service import ollama_service
        from sqlalchemy import select, func
        from backend.database import FieldFailureDB
        
        # Get stats
        total_result = await session.execute(select(func.count(FieldFailureDB.id)))
        total_failures = total_result.scalar() or 0
        
        repeat_result = await session.execute(select(func.count(FieldFailureDB.id)).where(FieldFailureDB.is_repeat == True))
        repeat_failures = repeat_result.scalar() or 0
        
        system_prompt = "You are the Field Failures Assistant for ESAB R&D. Keep it brief (2 sentences max), conversational, and do not use greetings or sign-offs."
        prompt = (
            f"Write a short, professional status briefing for an engineer entering the Field Failures workspace.\n"
            f"Here are the current stats: There are {total_failures} total failures in the database, "
            f"and {repeat_failures} of them are Critical Repeat Failures.\n"
            f"Highlight the repeat failures as needing immediate root cause analysis."
        )
        
        response = await ollama_service.generate_response(prompt, system_prompt)
        return response if response else f"Welcome to the Field Failures workspace. There are currently {repeat_failures} critical repeat failures requiring attention."
    
    async def _analyze_repeat_failures(self, region: Region, session: AsyncSession, kb_results: List) -> str:
        """Analyze repeat failures"""
        # Query for repeat failures
        result = await session.execute(
            select(FieldFailureDB).where(
                FieldFailureDB.is_repeat == True
            ).order_by(FieldFailureDB.failure_date.desc())
        )
        repeat_failures = result.scalars().all()
        
        response = f"## ⚠️ Repeat Failure Analysis - {region.value}\n\n"
        
        if repeat_failures:
            response += "**Identified Repeat Failures:**\n"
            for failure in repeat_failures:
                response += f"\n🔴 **{failure.failure_id}** - {failure.product_id}\n"
                response += f"   Component: {failure.component_id or 'N/A'}\n"
                response += f"   Description: {failure.description}\n"
                if failure.root_cause:
                    response += f"   Root Cause: {failure.root_cause}\n"
        else:
            response += "✅ No repeat failures detected in the current dataset.\n"
        
        response += "\n---\n**💡 Recommended Actions:**\n"
        if kb_results:
            response += f"{kb_results[0]['formatted_text']}\n"
        else:
            response += """
- Trigger CAPA (Corrective and Preventive Action)
- Perform thorough root cause analysis
- Implement design review and validation
- Update test procedures to catch similar issues
"""
        
        return response.strip()
    
    async def _analyze_failure_trends(self, region: Region, session: AsyncSession, kb_results: List) -> str:
        """Analyze failure trends"""
        # Get failure counts by product
        result = await session.execute(
            select(
                FieldFailureDB.product_id,
                func.count(FieldFailureDB.id).label('count')
            ).group_by(FieldFailureDB.product_id).order_by(func.count(FieldFailureDB.id).desc())
        )
        trends = result.all()
        
        response = f"## 📊 Field Failure Trends - {region.value}\n\n"
        
        if trends:
            response += "**Failure Count by Product:**\n"
            for product_id, count in trends[:5]:
                response += f"\n- **{product_id}**: {count} failures\n"
        else:
            response += "No failure data available for trend analysis.\n"
        
        # Get component-level trends
        result = await session.execute(
            select(
                FieldFailureDB.component_id,
                func.count(FieldFailureDB.id).label('count')
            ).where(
                FieldFailureDB.component_id.isnot(None)
            ).group_by(FieldFailureDB.component_id).order_by(func.count(FieldFailureDB.id).desc())
        )
        comp_trends = result.all()
        
        if comp_trends:
            response += "\n**Failure Count by Component:**\n"
            for comp_id, count in comp_trends[:5]:
                response += f"- **{comp_id}**: {count} failures\n"
        
        response += "\n---\n**💡 Analysis Recommendations:**\n"
        if kb_results:
            response += f"{kb_results[0]['formatted_text']}\n"
        else:
            response += "Use Pareto analysis to prioritize corrective actions.\n"
        
        return response.strip()
    
    async def _analyze_specific_failure(self, failure_id: str, session: AsyncSession, kb_results: List) -> str:
        """Analyze specific failure"""
        result = await session.execute(
            select(FieldFailureDB).where(FieldFailureDB.failure_id == failure_id)
        )
        failure = result.scalar_one_or_none()
        
        if not failure:
            return f"❌ Failure {failure_id} not found in the system."
        
        response = f"""
## 🔍 Failure Analysis: {failure.failure_id}

**Product:** {failure.product_id}
**Component:** {failure.component_id or 'Not specified'}
**Region:** {failure.region}
**Date:** {failure.failure_date.strftime('%Y-%m-%d')}

**Description:**
{failure.description}

**Root Cause:**
{failure.root_cause or 'Under investigation'}

**Repeat Failure:** {'⚠️ YES - Requires immediate attention' if failure.is_repeat else '✅ No'}

---
**💡 Engineering Guidance:**
"""
        if kb_results:
            response += f"\n{kb_results[0]['formatted_text']}\n"
        
        return response.strip()
    
    async def _general_field_failure_guidance(self, region: Region, session: AsyncSession, kb_results: List) -> str:
        """General field failure guidance"""
        # Get recent failures count
        result = await session.execute(
            select(func.count(FieldFailureDB.id))
        )
        total_failures = result.scalar()
        
        response = f"""
## 📋 Field Failure Management - {region.value}

**Current Status:**
- Total Failures in Database: {total_failures}

**Key Activities:**
1. Monitor field return rates by product and region
2. Perform root cause analysis for all failures
3. Identify and address repeat failures immediately
4. Update design and test procedures based on learnings

**Repeat Failure Criteria:**
- Same failure mode in >3 units within 6 months
- OR >5% field return rate for specific product variant
- Triggers mandatory CAPA and design review

---
**💡 Best Practices:**
"""
        if kb_results:
            for kb in kb_results:
                response += f"\n{kb['formatted_text']}\n"
        
        return response.strip()
