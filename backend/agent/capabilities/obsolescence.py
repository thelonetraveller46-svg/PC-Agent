"""
Component Obsolescence Management Capability
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.database import ComponentDB
from backend.integrations import get_plm_connector
from typing import Dict, List

class ObsolescenceCapability:
    """Handle component obsolescence and alternate recommendations"""
    
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """Process component obsolescence queries"""
        
        # Search knowledge base
        kb_results = knowledge_base.get_capability_context(query, entities, max_results=2)
        
        # If specific component mentioned, get details
        if entities.get('component_ids'):
            return await self._analyze_component(entities['component_ids'][0], session, kb_results)
        
        # Check for obsolescence-related keywords
        if any(word in query.lower() for word in ['obsolete', 'nrnd', 'alternate', 'replacement']):
            return await self._list_obsolete_components(session, kb_results)
        
        return await self._general_obsolescence_guidance(kb_results)
    
    async def _analyze_component(self, component_id: str, session: AsyncSession, kb_results: List) -> str:
        """Analyze specific component lifecycle status — enriched with live PLM data and LLM formatting"""
        from backend.utils.ollama_service import ollama_service
        
        result = await session.execute(
            select(ComponentDB).where(ComponentDB.component_id == component_id)
        )
        component = result.scalar_one_or_none()

        if not component:
            return f"❌ Component {component_id} not found in the system."

        data_str = f"Component ID: {component.component_id}\nName: {component.name}\nCategory: {component.category}\nManufacturer: {component.manufacturer}\nLifecycle Status: {component.lifecycle_status}\n"
        if component.last_time_buy_date:
            data_str += f"Last Time Buy: {component.last_time_buy_date.strftime('%Y-%m-%d')}\n"

        # ── PLM Enrichment ──────────────────────────────────────────────────────
        try:
            plm = get_plm_connector()
            plm_data = plm.get_part_lifecycle(component_id)
            if plm_data:
                data_str += f"\n[PLM DATA]\nPLM Status: {plm_data.lifecycle_status}\nManufacturer: {plm_data.manufacturer}\n"
                if plm_data.last_time_buy:
                    data_str += f"Last Time Buy (PLM): {plm_data.last_time_buy}\n"
                if plm_data.alternates:
                    data_str += f"Approved Alternates: {', '.join(plm_data.alternates)}\n"
                    for alt_id in plm_data.alternates[:2]:
                        alt = plm.get_part_lifecycle(alt_id)
                        if alt:
                            data_str += f"Alternate Details - {alt_id}: {alt.part_name} — {alt.lifecycle_status}\n"
        except Exception:
            pass  # PLM enrichment is best-effort

        if kb_results:
            data_str += f"\n[KNOWLEDGE BASE CONTEXT]\n{kb_results[0]['formatted_text']}\n"

        system_prompt = (
            "You are the ESAB Component Obsolescence Analyst. Your job is to format the raw component data into a highly professional, visually appealing analysis.\n\n"
            "Include the following sections strictly formatted as requested:\n\n"
            "### 🔧 Component Overview\n"
            "Brief summary of the component, status, and manufacturer.\n\n"
            "### ⏳ Lifecycle Timeline\n"
            "Create a `mermaid` timeline showing the lifecycle progression. Example syntax:\n"
            "```mermaid\n"
            "timeline\n"
            "  title Lifecycle Status\n"
            "  Active : Available\n"
            "  NRND : Not Recommended\n"
            "  Obsolete : Current Status\n"
            "```\n"
            "Adapt the timeline depending on the current status (Active, NRND, or Obsolete).\n\n"
            "### 🔄 Approved Alternates\n"
            "If alternates exist, display them in a Markdown table with columns: 'Alternate Part', 'Name', 'Status'. If none exist, state that no alternates are approved.\n\n"
            "### 💡 Engineering Guidance\n"
            "Synthesize the Knowledge Base Context into a clear recommendation."
        )
        
        user_prompt = f"Raw Data:\n{data_str}\n\nFormat this into the requested structured response."
        
        analysis = await ollama_service.generate_response(user_prompt, system_prompt)
        
        if not analysis:
            return f"❌ Component {component_id} found, but LLM analysis failed. Raw status: {component.lifecycle_status}"
            
        return analysis.strip()
    
    async def _list_obsolete_components(self, session: AsyncSession, kb_results: List) -> str:
        """List obsolete and NRND components"""
        result = await session.execute(
            select(ComponentDB).where(
                ComponentDB.lifecycle_status.in_(['NRND', 'Obsolete'])
            ).order_by(ComponentDB.lifecycle_status.desc())
        )
        components = result.scalars().all()
        
        response = "## ⚠️ Obsolete & NRND Components\n\n"
        
        if components:
            response += "**Components Requiring Attention:**\n"
            for comp in components:
                status_icon = '❌' if comp.lifecycle_status == 'Obsolete' else '⚠️'
                response += f"\n{status_icon} **{comp.component_id}** - {comp.name}\n"
                response += f"   Status: {comp.lifecycle_status} | Category: {comp.category}\n"
        else:
            response += "✅ No obsolete components found.\n"
        
        response += "\n---\n**💡 Recommended Actions:**\n"
        if kb_results:
            response += f"{kb_results[0]['formatted_text']}\n"
        
        return response.strip()
    
    async def _general_obsolescence_guidance(self, kb_results: List) -> str:
        """Provide general obsolescence management guidance"""
        response = """
## 🔧 Component Obsolescence Management

**Key Activities:**
- Monitor NRND notices quarterly
- Maintain approved alternate list (AAL)
- Secure last-time-buy inventory for critical components
- Prioritize form-fit-function replacements

---
**💡 Best Practices:**
"""
        if kb_results:
            for kb in kb_results:
                response += f"\n{kb['formatted_text']}\n"
        
        return response.strip()
