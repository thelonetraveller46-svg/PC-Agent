"""
Test & Verification Capability
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, List

class TestVerificationCapability:
    """Handle test and verification scope recommendations"""
    
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """Process test and verification queries"""
        
        # Search knowledge base
        kb_results = knowledge_base.get_capability_context(query, entities, max_results=2)
        
        # Determine test type needed
        if any(word in query.lower() for word in ['component change', 'replacement', 'alternate']):
            return self._component_change_test_scope(kb_results)
        elif any(word in query.lower() for word in ['pcn', 'design change']):
            return self._design_change_test_scope(kb_results)
        elif any(word in query.lower() for word in ['qualification', 'new product']):
            return self._full_qualification_scope(kb_results)
        else:
            return self._general_test_guidance(kb_results)
    
    def _component_change_test_scope(self, kb_results: List) -> str:
        """Test scope for component changes"""
        response = """
## 🧪 Test Scope: Component Change

**Classification:**
- **Minor Change** (same manufacturer/family) → Delta testing
- **Major Change** (different technology/manufacturer) → Full qualification

### Delta Testing (Minor Change):
✅ **Functional Testing**
   - End-to-end system functionality
   - All operating modes verification

✅ **Thermal Stress Testing**
   - Thermal cycling: -40°C to +85°C, 100 cycles
   - High temperature operating life (HTOL): 1000 hours

✅ **EMC Pre-scan**
   - Conducted emissions sweep
   - Radiated emissions check

✅ **Accelerated Life Testing (ALT)**
   - Power cycling: Tj swing 100K, 10,000 cycles minimum
   - Vibration: Per IEC 60068-2-64

### Full Qualification (Major Change):
Above tests PLUS:
✅ Complete EMC compliance (all standards)
✅ Safety testing (UL, CE as applicable)
✅ Environmental testing (humidity, salt spray)
✅ Mechanical shock and vibration
✅ Full certification testing

**Estimated Duration:**
- Delta testing: 3-4 weeks
- Full qualification: 8-12 weeks

---
**💡 Engineering Insights:**
"""
        if kb_results:
            response += f"\n{kb_results[0]['formatted_text']}\n"
        
        return response.strip()
    
    def _design_change_test_scope(self, kb_results: List) -> str:
        """Test scope for design changes (PCN impact)"""
        response = """
## 🧪 Test Scope: Design Change / PCN Impact

**Assessment Criteria:**
1. Does the change affect safety-critical circuits? → Full safety retest
2. Does the change affect EMC performance? → EMC retest required
3. Does the change affect thermal characteristics? → Thermal validation
4. Does the change affect reliability? → Life testing required

**Typical Test Matrix:**

| Change Type | Functional | Thermal | EMC | Safety | Life Test |
|-------------|-----------|---------|-----|--------|-----------|
| Component spec change | ✅ | ✅ | Pre-scan | - | ✅ |
| PCB layout change | ✅ | ✅ | ✅ | If safety circuit affected | ✅ |
| Software update | ✅ | - | - | Depends | - |
| Material change | ✅ | ✅ | - | If safety part | ✅ |

**Regional Considerations:**
- **North America:** UL retest if safety circuit changed
- **Europe:** CE re-declaration if EMC affected
- **Asia Pacific:** CCC retest may be required

---
**💡 Best Practices:**
"""
        if kb_results:
            response += f"\n{kb_results[0]['formatted_text']}\n"
        
        return response.strip()
    
    def _full_qualification_scope(self, kb_results: List) -> str:
        """Full product qualification scope"""
        response = """
## 🧪 Full Product Qualification

### Phase 1: Design Verification Testing (DVT)
- Functional validation
- Performance characterization
- Thermal validation
- Initial EMC screening

### Phase 2: Regulatory Compliance
- EMC testing (EN 61000 series, FCC Part 15)
- Safety testing (UL, CE, regional)
- Environmental compliance (RoHS, REACH)

### Phase 3: Reliability Qualification
- HTOL: 1000+ hours at max temperature
- Thermal cycling: 500+ cycles
- Mechanical shock & vibration
- Power cycling validation
- MTBF estimation

### Phase 4: Production Validation
- First article inspection (FAI)
- Process capability studies
- Production test development

**Estimated Timeline:** 4-6 months
**Estimated Cost:** Depends on product complexity

---
**💡 Engineering Guidance:**
"""
        if kb_results:
            response += f"\n{kb_results[0]['formatted_text']}\n"
        
        return response.strip()
    
    def _general_test_guidance(self, kb_results: List) -> str:
        """General test and verification guidance"""
        response = """
## 🧪 Test & Verification Guidelines

**Test Philosophy:**
- Risk-based approach: Higher risk = more testing
- Traceability: All test results documented and traceable
- Consistency: Use approved test procedures

**Standard Test Categories:**
1. **Functional** - Verify all features work as specified
2. **Performance** - Measure against specifications
3. **Environmental** - Temperature, humidity, vibration
4. **EMC** - Emissions and immunity
5. **Safety** - Regulatory compliance
6. **Reliability** - Life testing, stress testing

**Documentation Required:**
- Test plans and procedures
- Test reports with pass/fail criteria
- Non-conformance reports (NCRs) for failures
- Root cause analysis for failures

---
**💡 Best Practices:**
"""
        if kb_results:
            for kb in kb_results:
                response += f"\n{kb['formatted_text']}\n"
        
        return response.strip()
