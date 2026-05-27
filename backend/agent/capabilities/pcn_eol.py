"""
PCN/EOL Analysis Capability
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.database import PCNDB
from backend.integrations import get_erp_connector
from typing import Dict, List

class PCNEOLCapability:
    """Handle PCN and EOL analysis queries"""
    
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """
        Process PCN/EOL related queries
        
        Args:
            query: User query
            entities: Extracted entities (PCN IDs, product IDs, etc.)
            region: Target region
            session: Database session
            knowledge_base: Knowledge base for context
            
        Returns:
            Formatted response
        """
        # Search knowledge base for relevant context
        kb_results = knowledge_base.get_capability_context(query, entities, max_results=2)
        
        # If specific PCN ID mentioned, get PCN details
        if entities.get('pcn_ids'):
            return await self._analyze_specific_pcn(entities['pcn_ids'][0], region, session, kb_results)
        
        # Otherwise, provide general PCN/EOL guidance
        return await self._general_pcn_guidance(query, region, session, kb_results)
    
    async def generate_briefing(self, session: AsyncSession) -> str:
        """Generate a proactive briefing for the PCN/EOL workspace"""
        from backend.utils.ollama_service import ollama_service
        from sqlalchemy import select, func
        from backend.database import PCNDB
        
        # Get stats
        total_result = await session.execute(select(func.count(PCNDB.id)))
        total_pcns = total_result.scalar() or 0
        
        high_result = await session.execute(select(func.count(PCNDB.id)).where(PCNDB.impact_level == "High"))
        high_impact = high_result.scalar() or 0
        
        system_prompt = "You are the PCN/EOL Assistant for ESAB R&D. Keep it brief (2 sentences max), conversational, and do not use greetings or sign-offs."
        prompt = (
            f"Write a short, professional status briefing for an engineer entering the PCN/EOL workspace.\n"
            f"Here are the current stats: There are {total_pcns} active PCNs, "
            f"and {high_impact} of them are High Impact.\n"
            f"Highlight the high impact ones as potentially stopping production if unaddressed, "
            f"and mention overall PCN resolution is in progress."
        )
        
        response = await ollama_service.generate_response(prompt, system_prompt)
        return response if response else f"Welcome to the PCN/EOL workspace. We currently have {high_impact} high impact PCNs that need immediate BOM impact analysis."
    
    async def _analyze_specific_pcn(self, pcn_id: str, region: Region, session: AsyncSession, kb_results: List) -> str:
        """Analyze impact of a specific PCN — enriched with live ERP inventory data"""
        result = await session.execute(
            select(PCNDB).where(PCNDB.pcn_id == pcn_id)
        )
        pcn = result.scalar_one_or_none()

        if not pcn:
            return f"❌ PCN {pcn_id} not found in the system. Please verify the PCN number."

        response = f"""
## 📋 PCN Analysis: {pcn.pcn_id}

**Title:** {pcn.title}

**Component:** {pcn.component_name} ({pcn.component_id})

**Impact Level:** {pcn.impact_level}

**Timeline:**
- Issue Date: {pcn.issue_date.strftime('%Y-%m-%d')}
- Effective Date: {pcn.effective_date.strftime('%Y-%m-%d')}

**Description:**
{pcn.description}

**Recommended Action:**
{pcn.recommended_action}

**Region Impact:** {"✅ Affects " + region.value if region else "Global impact"}
"""
        # ── ERP Enrichment ──────────────────────────────────────────────────────
        try:
            erp = get_erp_connector()
            inv = erp.get_inventory(pcn.component_id)
            if inv:
                avail_icon = "🟢" if inv.available_qty > 0 else "🔴"
                response += f"\n---\n**📦 ERP Inventory** *(via {erp.connector_name()}):*\n"
                response += f"- {avail_icon} Available Stock: **{inv.available_qty}** units (Total: {inv.stock_qty}, Reserved: {inv.reserved_qty})\n"
                response += f"- Warehouse: {inv.warehouse} | Unit Price: {inv.currency} {inv.unit_price:,.2f}\n"
                pos = erp.get_open_purchase_orders(pcn.component_id)
                if pos:
                    response += f"- Open POs: {len(pos)} order(s) pending from suppliers\n"
                    for po in pos[:2]:
                        response += f"  - {po.po_number}: {po.quantity} units from {po.supplier} (Expected: {po.expected_date})\n"
            else:
                response += "\n---\n**📦 ERP Inventory:** No stock record found for this component.\n"
        except Exception:
            pass  # ERP enrichment is best-effort

        response += f"""
---
**💡 Engineering Guidance:**
{kb_results[0]['formatted_text'] if kb_results else 'Follow standard PCN impact analysis procedures.'}
"""
        return response.strip()
    
    async def _general_pcn_guidance(self, query: str, region: Region, session: AsyncSession, kb_results: List) -> str:
        """Provide general PCN/EOL guidance"""
        
        # Get recent PCNs for the region
        result = await session.execute(
            select(PCNDB).order_by(PCNDB.issue_date.desc()).limit(5)
        )
        recent_pcns = result.scalars().all()
        
        response = f"""
## 📋 PCN/EOL Management - {region.value}

**Recent PCN Notices:**
"""
        if recent_pcns:
            for pcn in recent_pcns:
                response += f"\n- **{pcn.pcn_id}**: {pcn.title} ({pcn.impact_level} impact)"
        else:
            response += "\n- No recent PCN notices found"
        
        response += "\n\n---\n**💡 Best Practices:**\n"
        
        if kb_results:
            for kb in kb_results[:2]:
                response += f"\n{kb['formatted_text']}\n"
        else:
            response += """
- Review PCN notices weekly
- Assess impact across all affected products and regions
- Validate changes through appropriate testing
- Update documentation and certifications as needed
"""
        
        return response.strip()
