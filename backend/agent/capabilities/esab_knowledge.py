"""
ESAB Knowledge Base Capability
Specialized in deep retrieval from product-specific technical documentation
using a two-stage search strategy + Ollama LLM for grounded answer generation.
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, List, Optional
import re
import logging

logger = logging.getLogger(__name__)

# Distance threshold: results with higher distance are considered irrelevant
# Adjusted to 1.80 to capture technical context (ChromaDB L2 distance)
RELEVANCE_THRESHOLD = 1.80
# How many chunks to retrieve per stage
PRIMARY_RESULTS = 20   # Increased to 20 for broader candidate pool
GENERAL_RESULTS = 15   # general knowledge / all docs (only used as fallback)
# Max chunks to actually send to the LLM after ranking
MAX_CONTEXT_CHUNKS = 8  # Increased for technical context

# Common abbreviation expansions for welding / ESAB domain
QUERY_EXPANSIONS = {
    'wfs': 'wire feed speed',
    'wf': 'wire feed',
    'tig': 'TIG welding GTAW',
    'mig': 'MIG welding GMAW',
    'mma': 'MMA welding SMAW stick',
    'vrd': 'voltage reduction device',
    'oca': 'open circuit alarm',
    'ocv': 'open circuit voltage',
    'qset': 'QSet synergic',
    'hf': 'high frequency',
    'dc': 'direct current',
    'ac': 'alternating current',
}


def _extract_relevant_sentences(text: str, query: str, window: int = 3) -> str:
    """
    Return the sentences from `text` that are most relevant to `query`.

    Strategy:
      1. Extract key words from the query (stop-words removed).
      2. Score each sentence by how many key words it contains.
      3. Return up to `window` highest-scoring sentences in original order.
      If nothing scores > 0, return the full text as-is so we never give the LLM empty context.
    """
    stop_words = {
        'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'can', 'what', 'how', 'why', 'when', 'where',
        'which', 'who', 'whom', 'this', 'that', 'these', 'those', 'it', 'its',
        'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'and',
        'or', 'but', 'not', 'no', 'if', 'then', 'than', 'so', 'as', 'up',
        'also', 'about', 'me', 'my', 'tell',
    }
    # Extract meaningful keywords from the query
    query_words = set(
        w.lower() for w in re.findall(r'\b[a-zA-Z0-9-]{2,}\b', query)
        if w.lower() not in stop_words
    )

    if not query_words:
        return text

    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+|\n', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    # Score sentences
    scored: List[tuple] = []
    for i, sent in enumerate(sentences):
        sent_words = set(w.lower() for w in re.findall(r'\b[a-zA-Z0-9-]{2,}\b', sent))
        score = len(query_words & sent_words)
        scored.append((score, i, sent))

    if not scored or max(s[0] for s in scored) == 0:
        # No keyword overlap – return full text
        return text

    # Pick top `window` sentences by score, preserve original order
    top = sorted(scored, key=lambda x: -x[0])[:window]
    top_indices = sorted(t[1] for t in top)
    return ' '.join(sentences[i] for i in top_indices)


def _normalize_query(query: str) -> str:
    """
    Expand common abbreviations and normalize the query for better
    vector-search matching against technical PDF text.
    """
    words = query.lower().split()
    expanded = []
    for w in words:
        clean = w.strip('.,?!')
        if clean in QUERY_EXPANSIONS:
            expanded.append(QUERY_EXPANSIONS[clean])
        else:
            expanded.append(w)
    return ' '.join(expanded)


def _classify_query(query: str) -> str:
    """
    Classify the user query into one of the categories defined in the Manual-Intelligence System.
    """
    query_lower = query.lower()
    
    if re.search(r'\berror\b|err\s*\d+|code\s*\d+|\balarm\b|\bfault\b|\bwarning\b', query_lower):
        return "error_code_lookup"
    if re.search(r'\bhow to\b|\bsteps\b|\bprocedure\b|\btransfer\b|\bimport\b|\bexport\b', query_lower):
        return "procedure"
    if re.search(r'\bwhat is\b|\bfunction\b|\bparameter\b|\bsetting\b|\bcrater fill\b', query_lower):
        return "setting_explanation"
    if re.search(r'\bwhere is\b|\bmenu\b|\bnavigation\b|\blocated\b', query_lower):
        return "menu_navigation"
    if re.search(r'\bmaintenance\b|\bservice\b|\binterval\b', query_lower):
        return "maintenance"
    
    return "general_product_care"


def _extract_error_number(query: str) -> Optional[str]:
    """
    Extract a 1-3 digit error number from the query.
    Uses negative lookbehind to avoid matching digits inside product IDs (e.g., U82).
    """
    # Matches: "error 17", "err17", "17", but NOT "U82" or "EMP215"
    match = re.search(r'(?<![a-zA-Z])\b(?:error|err|code|fault|alarm)?\s*?(\d{1,3})\b', query, re.IGNORECASE)
    return match.group(1) if match else None


def _weighted_rerank(results: List[Dict], query: str, product_id: Optional[str], intent: str) -> List[Dict]:
    """
    Advanced reranking based on Manual-Intelligence weights:
    1. Product Match: +1.0
    2. Exact Code Match: +1.5
    3. Section-Heading Match: +0.8
    4. Chunk Type Match: +0.5
    """
    error_num = _extract_error_number(query)
    query_lower = query.lower()
    
    # Weights for subtraction from distance (lower distance = higher rank)
    W_PRODUCT = 1.0
    W_CODE = 1.5
    W_HEADING = 0.8
    W_TYPE = 0.5
    
    for r in results:
        metadata = r.get('metadata', {})
        text = r['text']
        # Distance is naturally [0, 2] in ChromaDB (L2). 
        # We start with the base distance and subtract 'bonuses'.
        score = r.get('distance', 1.0)
        
        # 1. Product Match
        if product_id and metadata.get('product_id') == product_id:
            score -= W_PRODUCT
            
        # 2. Exact Code/Keyword Match
        if error_num:
            # HIGHEST PRIORITY: exact error_number metadata match (per-entry chunks)
            if metadata.get('error_number') == error_num:
                score -= (W_CODE * 2.0)  # Maximum boost for exact metadata match
            elif re.search(rf'\b{error_num}\b', text):
                # Fallback: text-based match
                if metadata.get('category') == 'error_code':
                    score -= W_CODE
                else:
                    score -= (W_CODE * 0.5)
        
        # 3. Section-Heading Match
        if any(word in metadata.get('heading', '').lower() for word in query_lower.split() if len(word) > 3):
            score -= W_HEADING
            
        # 4. Chunk Type Match
        # If the intent matches the indexed chunk type, boost it.
        target_type_map = {
            "error_code_lookup": "error_code",
            "procedure": "procedure",
            "setting_explanation": "setting",
            "menu_navigation": "manual_navigation"
        }
        if metadata.get('category') == target_type_map.get(intent):
            score -= W_TYPE

        r['_adjusted_distance'] = score

    results.sort(key=lambda r: r.get('_adjusted_distance', r.get('distance', 1.0)))
    return results


def _assemble_context(results: List[Dict], intent: str) -> List[Dict]:
    """
    For procedures and error tables, we group adjacent chunks from the same section
    to ensure the LLM sees the full block (Anti-Failure Rule #4).
    """
    if not results:
        return []
        
    grouped = []
    seen_sections = set()
    
    # For procedures, we want to be more inclusive of siblings
    for r in results:
        metadata = r['metadata']
        section_key = f"{metadata.get('source')}_{metadata.get('heading')}"
        
        if section_key in seen_sections and intent in ("procedure", "error_code_lookup"):
            # We already have this section covered, skip to avoid redundancy
            continue
            
        seen_sections.add(section_key)
        grouped.append(r)
        
    return grouped

class ESABKnowledgeCapability:
    """Handle product-specific knowledge queries using the Manual-Intelligence System 6-step algorithm."""

    async def process(
        self,
        query: str,
        entities: Dict,
        region: Region,
        session: AsyncSession,
        knowledge_base,
    ) -> str:
        from backend.utils.ollama_service import ollama_service
        import json

        # ------------------------------------------------------------------ #
        # STEP 1 & 2 — IDENTIFY THE RIGHT DOCUMENT                           #
        # ------------------------------------------------------------------ #
        # Keywords extraction
        search_query = _normalize_query(query)
        registry_results = knowledge_base.search_registry(search_query)
        
        # Filter for relevant documents (Step 2.3 select most relevant)
        # We take docs with low distance or matching product IDs
        target_docs = []
        intent = _classify_query(query)
        product_ids = entities.get("product_ids", [])
        
        if not product_ids:
            return "Which machine or product are you getting this error or question on?"
            
        for reg in registry_results:
            meta = reg['metadata']
            # Match by product ID first
            if any(pid.upper() in meta.get('product_coverage', '').upper() for pid in product_ids):
                target_docs.append(reg)
            # Or by document name relevance (distance < 0.8 for registry matches)
            elif reg['distance'] < 0.8:
                target_docs.append(reg)
        
        # Fallback: If no explicit match in registry, use the top result from registry search
        if not target_docs and registry_results:
            target_docs = [registry_results[0]]

        if not target_docs:
            return "I could not find this information in any of the uploaded documents. Please check the document title or provide more context."

        # ------------------------------------------------------------------ #
        # STEP 3 & 4 — IDENTIFY SECTIONS & FETCH ANSWERS                     #
        # ------------------------------------------------------------------ #
        final_response_parts = []
        
        for doc in target_docs:
            doc_filename = doc['id']
            doc_meta = doc['metadata']
            
            # Identify relevant sections in THIS document (Step 3)
            # We use semantic search but restricted ONLY to this file
            doc_filter = {"source": {"$eq": doc_filename}}
            
            # Fetch a wider pool of candidates
            raw_chunks = knowledge_base.search(search_query, n_results=PRIMARY_RESULTS, where=doc_filter)
            
            if not raw_chunks:
                continue
                
            # Apply Manual-Intelligence reranking to bring exact matches (like Error 17) to the top
            product_id = product_ids[0] if product_ids else None
            reranked_chunks = _weighted_rerank(raw_chunks, query, product_id, intent)
            
            # Take the top results after reranking
            chunks = reranked_chunks[:MAX_CONTEXT_CHUNKS]
            
            if not chunks:
                continue
                
            # Collect all relevant sections (Step 3.2)
            # Group chunks by section to avoid fragmentation
            sections_found = {}
            for chunk in chunks:
                meta = chunk['metadata']
                section_title = f"§{meta.get('chapter', '0')} – {meta.get('section', 'General')}"
                if section_title not in sections_found:
                    sections_found[section_title] = []
                sections_found[section_title].append(chunk['text'])

            # Build context for LLM for THIS document
            sections_list = list(sections_found.keys())
            context_text = ""
            for title, texts in sections_found.items():
                context_text += f"\n\n--- SECTION: {title} ---\n" + "\n".join(texts)

            # LLM prompt for THIS document
            system_prompt = (
                "You are an expert technical assistant following the strict MANUAL-INTELLIGENCE SYSTEM.\n\n"
                "BOUNDARIES:\n"
                "- Only use information from the provided context. Do NOT use external knowledge.\n"
                "- Do NOT mix specifications from different documents.\n"
                "- Quote exact values (voltages, steps, specs) verbatim.\n"
                "- For procedures: use numbered steps exactly as written.\n"
                "- For safety content: reproduce WARNING/CAUTION/NOTE notices verbatim.\n\n"
                "Provide a clear, detailed technical answer based exclusively on the provided context. "
                "Use headers, numbered steps, or bullet points where appropriate for readability."
            )

            user_prompt = (
                f"DOCUMENT: {doc_meta.get('doc_name')} ({doc_meta.get('doc_id')})\n"
                f"USER QUESTION: {query}\n\n"
                f"CONTEXT FROM DOCUMENT:\n{context_text}\n\n"
                "Draft the response for this specific document following all Step 4 and Step 5 rules."
            )

            doc_answer = await ollama_service.generate_response(user_prompt, system_prompt)
            if doc_answer:
                final_response_parts.append(doc_answer.strip())

        if not final_response_parts:
            return "I could not find the relevant information within the identified documents."

        # STEP 6 — Combine responses if multiple documents (separated by separators)
        return "\n\n---\n\n".join(final_response_parts)
