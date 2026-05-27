"""
Product Care Orchestrator Agent - Main Orchestrator
"""
from backend.models import QueryRequest, AgentResponse, IntentType, Region
from backend.agent.intent_classifier import IntentClassifier
from backend.agent.knowledge_base import KnowledgeBase
from backend.agent.capabilities.pcn_eol import PCNEOLCapability
from backend.agent.capabilities.obsolescence import ObsolescenceCapability
from backend.agent.capabilities.power_electronics import PowerElectronicsCapability
from backend.agent.capabilities.test_verification import TestVerificationCapability
from backend.agent.capabilities.aftermarket import AftermarketCapability
from backend.agent.capabilities.software import SoftwareCapability
from backend.agent.capabilities.field_issue_requirement import FieldIssueRequirementCapability
from backend.agent.capabilities.esab_knowledge import ESABKnowledgeCapability
from backend.agent.capabilities.daily_standup import DailyStandupCapability
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from typing import Dict

logger = logging.getLogger(__name__)

class ProductCareOrchestrator:
    """
    Main orchestrator for Product Care Agent
    Routes queries to appropriate capabilities
    """
    
    def __init__(self, knowledge_base: KnowledgeBase):
        self.intent_classifier = IntentClassifier()
        self.knowledge_base = knowledge_base
        
        # Initialize capabilities
        self.capabilities = {
            IntentType.PCN_EOL_ANALYSIS: PCNEOLCapability(),
            IntentType.COMPONENT_OBSOLESCENCE: ObsolescenceCapability(),
            IntentType.POWER_ELECTRONICS: PowerElectronicsCapability(),
            IntentType.TEST_VERIFICATION: TestVerificationCapability(),
            IntentType.FIELD_FAILURE: AftermarketCapability(),
            IntentType.SOFTWARE_VERSION: SoftwareCapability(),
            IntentType.ESAB_KNOWLEDGE: ESABKnowledgeCapability(),
            IntentType.FIELD_ISSUE_REQUIREMENT: FieldIssueRequirementCapability(),
            IntentType.DAILY_STANDUP: DailyStandupCapability(),
        }
    
    async def process_query(self, request: QueryRequest, session: AsyncSession) -> AgentResponse:
        """
        Process user query and route to appropriate capability
        
        Args:
            request: Query request with query text and region
            session: Database session
            
        Returns:
            AgentResponse with answer and metadata
        """
        # 0. Language Detection & Translation
        original_query = request.query
        detected_language, english_query = await self._translate_to_english(original_query)
        
        # 0.5. File Context Injection (Phase 2)
        file_context = ""
        if request.context and "file_metadata" in request.context:
            meta = request.context["file_metadata"]
            file_context = f"[Context: Analyzing uploaded file {meta.get('filename')} ({meta.get('type')}). Analysis provided: {meta.get('analysis_summary')}]\n"
            english_query = file_context + english_query

        # 0.6. Conversational Memory (Error Code Follow-ups)
        # Check if the last query was an error code lookup that asked for a product
        try:
            from sqlalchemy import select
            from backend.database import QueryHistoryDB
            
            result = await session.execute(
                select(QueryHistoryDB).order_by(QueryHistoryDB.timestamp.desc()).limit(1)
            )
            last_entry = result.scalars().first()
            if last_entry and "Which machine or product" in last_entry.response:
                import re
                # Generalize: If the current query contains a product ID, merge it with the last query
                # This handles "MMA functions" -> "renegade" correctly.
                current_entities = self.intent_classifier.extract_entities(english_query)
                if current_entities.get("product_ids") and len(english_query.split()) <= 3:
                    logger.info(f"Merging conversational context: {last_entry.query} + {english_query}")
                    english_query = f"{last_entry.query} on {english_query}"
                    original_query = f"{last_entry.query} on {original_query}"
                # Old fallback for error code queries that don't match the entity extractor perfecty:
                elif bool(re.search(r'\berror\b|err\s*\d+|code\s*\d+', last_entry.query, re.IGNORECASE)):
                    if not bool(re.search(r'\berror\b|err\s*\d+|code\s*\d+', english_query, re.IGNORECASE)):
                        logger.info(f"Merging error code context: {last_entry.query} + {english_query}")
                        english_query = f"{last_entry.query} on {english_query}"
                        original_query = f"{last_entry.query} on {original_query}"
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"History context fetch failed: {e}")

        # Extract entities (using English query)
        entities = self.intent_classifier.extract_entities(english_query)
        
        # If a specific capability is selected (tab mode), skip intent classification
        if request.capability:
            try:
                intent = IntentType(request.capability)
                confidence = 1.0  # Direct selection = full confidence
            except ValueError:
                intent, confidence = self.intent_classifier.classify(english_query)
        else:
            # Normal mode: classify intent
            intent, confidence = self.intent_classifier.classify(english_query)
            
        # Futuristic Option: Dynamic LLM Entity Extraction Fallback
        # If the intent requires a product ID but none was found via regex, ask the LLM.
        intents_needing_products = {
            IntentType.ESAB_KNOWLEDGE, 
            IntentType.FIELD_FAILURE, 
            IntentType.FIELD_ISSUE_REQUIREMENT,
            IntentType.SOFTWARE_VERSION
        }
        if intent in intents_needing_products and not entities.get("product_ids"):
            llm_product = await self._extract_product_with_llm(english_query)
            if llm_product:
                logger.info(f"LLM dynamically extracted product: {llm_product}")
                entities["product_ids"] = [llm_product]
        
        # Route to appropriate capability
        if intent in self.capabilities:
            capability = self.capabilities[intent]
            answer = await capability.process(
                query=english_query,
                entities=entities,
                region=request.region,
                session=session,
                knowledge_base=self.knowledge_base
            )
        else:
            # General product care query
            answer = await self._handle_general_query(english_query, request.region)
        
        # 5. Optional: Refine response with LM Studio (single pass only).
        # Capabilities that already generate a grounded LLM answer internally are
        # SKIPPED here to avoid a costly and redundant second LLM pass:
        #   - ESAB_KNOWLEDGE  — runs full RAG + LLM internally
        #   - FIELD_ISSUE_REQUIREMENT — builds its own LLM-refined answer
        #   - PCN_EOL         — calls ollama_service.generate_response inside pcn_processor
        #   - FIELD_FAILURE   — calls ollama_service.generate_response for briefings
        _SKIP_REFINEMENT = {
            IntentType.ESAB_KNOWLEDGE,
            IntentType.FIELD_ISSUE_REQUIREMENT,
            IntentType.PCN_EOL_ANALYSIS,
            IntentType.FIELD_FAILURE,
            IntentType.COMPONENT_OBSOLESCENCE,
            IntentType.DAILY_STANDUP,
            IntentType.GENERAL_PRODUCT_CARE,
        }
        from backend.config import settings
        from backend.utils.ollama_service import ollama_service
        if settings.USE_LOCAL_LLM and intent not in _SKIP_REFINEMENT:
            system_prompt = (
                "You are the ESAB Global Product Care Chat Assistant. "
                "Always respond in English. "
                "Provide engineering support in a professional, direct, and conversational chat style. "
                "STRICT GROUNDING RULES: "
                "1. Use ONLY the Relevant Technical Data provided below to answer. "
                "2. If the data DOES NOT contain the answer, say: I'm sorry, but I couldn't find specific technical details for that in the current ESAB manuals. "
                "3. Cite your sources. If the data mentions a SOURCE (e.g., Aristo W82-IM.pdf), include it in your response. "
                "4. Do NOT use email-style greetings or sign-offs. "
                "5. Maintain a professional ESAB engineering tone."
            )
            
            prompt = (
                f"User Query: {english_query}\n\n"
                f"Relevant Technical Data:\n{answer}\n\n"
                f"Based strictly on the data above, provide a precise and professional chat response. "
                f"If the response includes technical steps or specs, mention the source file name."
            )
            
            refined_answer = await ollama_service.generate_response(prompt, system_prompt)
            if refined_answer:
                answer = refined_answer
        
        # 6. Translate Answer Back (if needed)
        if detected_language.lower() not in ['english', 'en']:
            answer = await self._translate_answer(answer, detected_language)

        # Get owner info for this intent
        from backend.config import settings
        owner_info = settings.CAPABILITY_OWNERS.get(intent.value, settings.CAPABILITY_OWNERS["general_product_care"])
        
        # Create response
        response = AgentResponse(
            query=original_query,
            intent=intent,
            answer=answer,
            confidence=confidence,
            sources=["Knowledge Base", "Product Care Database"],
            region=request.region,
            owner=owner_info,
            metadata={
                "entities": entities,
                "capability": intent.value,
                "detected_language": detected_language
            }
        )
        
        return response
    
    async def _translate_to_english(self, query: str) -> tuple[str, str]:
        """Detect language and translate to English."""
        import re as _re
        
        # Heuristic: if the query is primarily ASCII (Latin letters, digits,
        # punctuation, common symbols), treat it as English directly.
        # This prevents the LLM from misclassifying short technical queries
        # like "Err-17" as Japanese or other non-Latin languages.
        ascii_chars = sum(1 for c in query if ord(c) < 128)
        if len(query) > 0 and (ascii_chars / len(query)) >= 0.85:
            return "English", query
        
        from backend.utils.ollama_service import ollama_service
        
        system_prompt = "You are a highly capable translation assistant."
        prompt = (
            f"Analyze the following text.\n"
            f"1. Document its original language.\n"
            f"2. Translate it to English. If it is already English, keep it exactly as is.\n"
            f"Output exactly in this format:\n"
            f"LANGUAGE: [Language Name]\n"
            f"ENGLISH: [English Translation]\n"
            f"\nText: {query}"
        )
        
        res = await ollama_service.generate_response(prompt, system_prompt)
        
        lang = "English"
        english_text = query
        
        if res:
            lines = res.strip().split('\n')
            for i, line in enumerate(lines):
                if line.startswith('LANGUAGE:'):
                    lang = line.replace('LANGUAGE:', '').strip()
                elif line.startswith('ENGLISH:'):
                    english_text = '\n'.join([lines[j].replace('ENGLISH:', '').strip() for j in range(i, len(lines))])
                    break
        
        # Clean up any potential markdown weirdness from the LLM
        english_text = english_text.replace("```", "").strip()
        
        # Fallback if parsing failed
        if not english_text:
            english_text = query
            
        return lang, english_text

    async def _extract_product_with_llm(self, query: str) -> str | None:
        """Dynamically extract the product or machine name from the query using the LLM."""
        from backend.utils.ollama_service import ollama_service
        
        system_prompt = (
            "You are an entity extraction assistant. Your job is to extract the ESAB product "
            "or machine name mentioned in the user's query.\n"
            "Return ONLY the product name, nothing else. If no product is mentioned, return NONE."
        )
        prompt = (
            f"Query: {query}\n\n"
            "Extract the product/machine name. Examples:\n"
            "- 'how does crater fill work on 500i echo' -> 500I ECHO\n"
            "- 'error 17 on warrior 400' -> WARRIOR 400\n"
            "- 'what is PCN?' -> NONE\n"
            "Product name:"
        )
        
        res = await ollama_service.generate_response(prompt, system_prompt)
        if res:
            cleaned = res.strip().upper()
            if cleaned and cleaned != "NONE" and "NONE" not in cleaned:
                # Remove quotes or markdown if the LLM adds them
                cleaned = cleaned.replace('"', '').replace('`', '').replace("'", "").strip()
                return cleaned
        return None

    async def _translate_answer(self, answer: str, target_language: str) -> str:
        """Translate the final answer back to the user's original language."""
        from backend.utils.ollama_service import ollama_service
        
        system_prompt = "You are a professional technical translator for ESAB."
        prompt = (
            f"Translate the following technical answer into {target_language}. "
            f"Maintain the professional engineering tone and exact formatting (including markdown and source citations). "
            f"Return ONLY the translated text, without intro or outro.\n\n"
            f"Answer to translate:\n{answer}"
        )
        
        translated = await ollama_service.generate_response(prompt, system_prompt)
        return translated.strip() if translated and translated.strip() else answer
    
    async def _handle_general_query(self, query: str, region: Region) -> str:
        """Handle general product care queries"""
        
        # 1. Detect simple greetings for a natural response
        greetings = {
            "hello", "hi", "hey", "greetings", "good morning", "good afternoon", 
            "good evening", "howdy", "hi there", "hello there"
        }
        # Clean query for checking
        clean_q = query.lower().strip().rstrip('!?.')
        if clean_q in greetings:
            return (
                f"Hello! I am your **ESAB Global Product Care Assistant** for the {region.value} region. "
                "I'm ready to help you with technical inquiries, PCN/EOL analysis, component obsolescence, "
                "and field failure investigations. How can I assist you today?\n\n"
                "*(Reminder: Please don't forget to log your daily standup! You can do so right here in the chat by saying something like: 'Here is my update: Yesterday I..., Today I..., Blockers: ...' or use the Daily Standup form in the sidebar.)*"
            )

        # 2. Search knowledge base without product matching to avoid random manual chunks
        kb_results = self.knowledge_base.get_capability_context(query, {}, max_results=2)
        
        response = f"""
## 🤖 ESAB Global Product Care Orchestrator Agent

Thank you for your query! I'm here to help with:

✅ **PCN/EOL Analysis** - Impact assessment and recommended actions
✅ **Component Obsolescence** - Lifecycle status and approved alternates  
✅ **Power Electronics** - Sustenance guidance and technical support
✅ **Test & Verification** - Test scope and validation requirements
✅ **Field Failures** - Aftermarket analysis and repeat failure identification
✅ **Software Versions** - Production vs customer deployments and upgrade recommendations

**Region:** {region.value}

---
**💡 Related Information:**
"""
        
        if kb_results:
            for kb in kb_results[:2]:
                response += f"\n{kb['formatted_text']}\n"
        else:
            response += """
Please ask me specific questions about:
- PCN notices and their impacts
- Component obsolescence and alternates
- Power electronics sustenance
- Test requirements for changes
- Field failure analysis
- Software version tracking and upgrades
"""
        
        return response.strip()
