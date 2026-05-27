"""
Power Electronics Sustenance Capability
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, List

class PowerElectronicsCapability:
    """Handle power electronics sustenance queries"""
    
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """Process power electronics related queries"""
        
        # Search knowledge base for power electronics guidance
        kb_results = knowledge_base.get_capability_context(query, entities, max_results=2)
        
        # Determine query type
        if any(word in query.lower() for word in ['igbt', 'mosfet', 'module', 'replacement']):
            return self._component_replacement_guidance(kb_results)
        elif any(word in query.lower() for word in ['thermal', 'cooling', 'temperature']):
            return self._thermal_management_guidance(kb_results)
        elif any(word in query.lower() for word in ['gate', 'driver', 'switching']):
            return self._gate_driver_guidance(kb_results)
        else:
            return self._general_power_electronics_guidance(kb_results)
    
    def _component_replacement_guidance(self, kb_results: List) -> str:
        """Guidance for power component replacement"""
        response = """
## ⚡ Power Electronics Component Replacement

**Critical Parameters to Verify:**
- Vce(sat) - Collector-Emitter Saturation Voltage
- Switching losses (Eon, Eoff)
- Thermal resistance (Rth j-c)
- Gate charge (Qg)
- Short circuit withstand time (tsc)

**Validation Requirements:**
✅ Electrical parameter comparison
✅ Thermal cycling tests (IEC 60068-2-14)
✅ Power cycling validation
✅ EMC pre-scan
✅ Thermal imaging under load

---
**💡 Engineering Insights:**
"""
        if kb_results:
            for kb in kb_results[:2]:
                response += f"\n{kb['formatted_text']}\n"
        
        return response.strip()
    
    def _thermal_management_guidance(self, kb_results: List) -> str:
        """Thermal management guidance"""
        response = """
## 🌡️ Power Electronics Thermal Management

**Key Considerations:**
- Junction temperature must stay within datasheet limits (typically <150°C)
- Verify heatsink thermal resistance matches requirements
- Check thermal interface material (TIM) specification
- Ensure adequate airflow (CFM) for forced cooling

**Common Issues:**
⚠️ Thermal runaway due to inadequate cooling
⚠️ TIM degradation over time
⚠️ Blocked airflow paths

**Validation:**
- Measure case temperature under worst-case load
- Perform thermal cycling (Tj min to Tj max)
- Long-term thermal stress testing

---
**💡 Additional Guidance:**
"""
        if kb_results:
            response += f"\n{kb_results[0]['formatted_text'] if kb_results else ''}\n"
        
        return response.strip()
    
    def _gate_driver_guidance(self, kb_results: List) -> str:
        """Gate driver and switching guidance"""
        response = """
## 🔌 Gate Driver & Switching

**Key Parameters:**
- Gate driver voltage (Vge): typically +15V/-8V for IGBTs
- Gate resistor (Rg) - controls dv/dt and di/dt
- Turn-on/turn-off delays
- Miller plateau voltage

**Common Failure Modes:**
❌ Gate driver IC failure (overvoltage, EMI)
❌ Shoot-through due to insufficient dead-time
❌ Oscillations from layout parasitics

**Design Verification:**
- Measure gate waveforms at IGBT/MOSFET pins
- Check dv/dt and di/dt are within limits
- Verify EMI immunity of gate driver circuit

---
**💡 Engineering Notes:**
"""
        if kb_results:
            response += f"\n{kb_results[0]['formatted_text'] if kb_results else ''}\n"
        
        return response.strip()
    
    def _general_power_electronics_guidance(self, kb_results: List) -> str:
        """General power electronics guidance"""
        response = """
## ⚡ Power Electronics Sustenance

**Focus Areas:**
1. **Component Selection** - IGBT/MOSFET ratings and characteristics
2. **Thermal Management** - Cooling, heatsinks, TIM
3. **Gate Drivers** - Proper gate drive voltage and timing
4. **Layout** - Minimize parasitics, proper grounding
5. **Protection** - Overcurrent, overvoltage, overtemperature

**Testing Requirements:**
- Full load thermal testing
- Transient response validation
- EMC compliance verification
- Accelerated life testing (ALT)

---
**💡 Best Practices:**
"""
        if kb_results:
            for kb in kb_results:
                response += f"\n{kb['formatted_text']}\n"
        
        return response.strip()
