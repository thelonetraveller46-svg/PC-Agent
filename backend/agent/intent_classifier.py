"""
Intent classification for routing queries to appropriate capabilities
"""
from backend.models import IntentType
from typing import Tuple
import re

class IntentClassifier:
    """Rule-based intent classifier using keyword matching"""
    
    def __init__(self):
        self.intent_patterns = {
            IntentType.PCN_EOL_ANALYSIS: [
                r'\bpcn\b', r'\beol\b', r'end.of.life', r'product change notice',
                r'impact', r'notice', r'discontinu', r'phase.out'
            ],
            IntentType.COMPONENT_OBSOLESCENCE: [
                r'\bobsolete\b', r'\bobsolescence\b', r'nrnd', r'not recommended',
                r'alternate', r'replacement', r'substitute', r'last.time.buy',
                r'component.*lifecycle', r'part.*status'
            ],
            IntentType.POWER_ELECTRONICS: [
                r'power\s+(module|electronic|supply|converter)', r'\bigbt\b', r'\bmosfet\b',
                r'power\s+stage', r'inverter', r'rectifier', r'power\s+circuit',
                r'power\s+component', r'switching', r'gate\s+driver'
            ],
            IntentType.TEST_VERIFICATION: [
                r'\btest\b', r'\btesting\b', r'verification', r'validation',
                r'test\s+case', r'test\s+scope', r'test\s+requirement',
                r'certification', r'qualify', r'test\s+plan'
            ],
            IntentType.FIELD_FAILURE: [
                r'field\s+failure', r'aftermarket', r'warranty', r'failure.*field',
                r'repeat\s+failure', r'defect', r'rma', r'return', r'customer\s+issue',
                r'failure\s+trend', r'failure\s+rate', r'reliability'
            ],
            IntentType.SOFTWARE_VERSION: [
                r'\bsoftware\b', r'\bfirmware\b', r'\bversion\b', r'upgrade', r'update',
                r'deployment', r'customer.*software', r'production.*version',
                r'software.*status', r'patch', r'release', r'install'
            ],
            IntentType.ESAB_KNOWLEDGE: [
                # General question triggers
                r'what\s+is', r'what\s+are', r'how\s+to', r'how\s+do',
                r'explain', r'describe', r'tell\s+me', r'what\s+does',
                r'definition\s+of', r'meaning\s+of',
                # Documentation / product info
                r'esab\s+knowledge', r'product\s+manual', r'technical\s+guide',
                r'how\s+it\s+works', r'manual', r'datasheet', r'specification',
                r'product\s+info', r'product\s+spec', r'technical\s+spec',
                # Welding process terms
                r'crater\s+fill', r'burnback', r'hot\s+start', r'arc\s+force',
                r'synergic', r'synergy', r'pulse', r'mig\s+weld', r'tig\s+weld',
                r'mma\s+weld', r'shielding\s+gas', r'wire\s+feed', r'wire\s+speed',
                r'weld\s+program', r'weld\s+process', r'weld\s+procedure',
                r'arc\s+start', r'arc\s+stop', r'arc\s+length', r'arc\s+control',
                r'current\s+control', r'voltage\s+control', r'heat\s+input',
                r'duty\s+cycle', r'inductance', r'weld\s+mode', r'weld\s+set',
                r'post\s+flow', r'pre\s+flow', r'gas\s+flow', r'gas\s+purge',
                # Electrical / machine parameters
                r'voltage', r'current', r'ampere', r'amp\b', r'frequency',
                r'power\s+factor', r'efficiency', r'wire\s+diameter', r'electrode',
                # Settings / config / diagnostics
                r'setting', r'parameter', r'configuration', r'calibration',
                r'\berror\b', r'err\s*\d+', r'alarm', r'fault', r'diagnostic',
                r'\btime\b', r'delay', r'speed',
            ],
            IntentType.FIELD_ISSUE_REQUIREMENT: [
                r'request\s+type', r'field\s+issue', r'enhancement', r'obsolescence',
                r'reported\s+by', r'product/platform', r'region', r'progress', r'summary',
                r'list\s+issues', r'\btrack\b', r'\bstatus\b'
            ],
            IntentType.DAILY_STANDUP: [
                r'standup', r'daily\s+update', r'daily\s+standup', r'my\s+update',
                r'log\s+my', r'yesterday.*today', r'today.*blockers'
            ],
        }
    
    def classify(self, query: str) -> Tuple[IntentType, float]:
        """
        Classify the intent of a query
        
        Args:
            query: User query string
            
        Returns:
            Tuple of (IntentType, confidence_score)
        """
        query_lower = query.lower()
        
        # Score each intent
        intent_scores = {}
        for intent, patterns in self.intent_patterns.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, query_lower))
                score += matches
            intent_scores[intent] = score
        
        # Find best match
        max_score = max(intent_scores.values())
        
        entities = self.extract_entities(query)
        entity_count = sum(len(v) for v in entities.values())
        
        # Pattern: generic question with no other intent match → ESAB_KNOWLEDGE
        general_question_pattern = re.compile(
            r'\b(what|how|why|when|where|which|explain|describe|tell\s+me|define|meaning|definition)\b',
            re.IGNORECASE
        )
        is_general_question = bool(general_question_pattern.search(query_lower))

        if max_score == 0 and entity_count == 0:
            # If user asked a question, try KB. Otherwise show general help.
            if is_general_question:
                return IntentType.ESAB_KNOWLEDGE, 0.5
            return IntentType.GENERAL_PRODUCT_CARE, 0.5
        
        # Get intent with highest score
        best_intent = max(intent_scores, key=intent_scores.get)
        
        # If no keywords matched but entities were found, default to ESAB_KNOWLEDGE
        if max_score == 0 and entity_count > 0:
            best_intent = IntentType.ESAB_KNOWLEDGE
        
        # Calculate confidence (normalize score + entity boost)
        confidence = min(0.9, 0.5 + (max_score * 0.1) + (entity_count * 0.1))
        
        return best_intent, confidence
    
    def extract_entities(self, query: str) -> dict:
        """
        Extract key entities from query
        
        Returns:
            Dictionary with extracted entities (PCN IDs, component IDs, product IDs, etc.)
        """
        entities = {
            'pcn_ids': [],
            'component_ids': [],
            'product_ids': [],
            'failure_ids': []
        }
        
        # Extract PCN IDs (format: PCN-XXXXX)
        pcn_matches = re.findall(r'PCN-?\d+', query, re.IGNORECASE)
        entities['pcn_ids'] = [pcn.upper() for pcn in pcn_matches]
        
        # Extract component IDs (format: COMP-XXXXX or C-XXXXX)
        comp_matches = re.findall(r'(?:COMP|C)-?\d+', query, re.IGNORECASE)
        entities['component_ids'] = [comp.upper() for comp in comp_matches]
        
        # Extract product IDs (e.g., U82, Warrior 400, Aristo Mig, Renegade)
        # Using a unified pattern across the system
        pref_list = "U82|W82|U6|W4|MA25|MIG|WARRIOR|ARISTO|REBEL|RENEGADE|SAVAGE|FEED|REMOTE|MTA|AT|RA|FS|M|ET|EMP|PAP"
        prod_pattern = rf'\b(?:{pref_list})\b|\b(?:U|W|EMP|ET)\d+[A-Z]*i?\b'
        prod_matches = re.findall(prod_pattern, query, re.IGNORECASE)
        entities['product_ids'] = [prod.upper() for prod in prod_matches if prod.strip()]
        
        # Extract failure IDs (format: FAIL-XXXXX or F-XXXXX)
        fail_matches = re.findall(r'(?:FAIL|F)-?\d+', query, re.IGNORECASE)
        entities['failure_ids'] = [fail.upper() for fail in fail_matches]
        
        return entities
