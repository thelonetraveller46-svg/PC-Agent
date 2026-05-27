"""
Software Version Management Capability
"""
from backend.models import Region
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, List

# We'll create a database model for this, but for now using in-memory data
SOFTWARE_VERSIONS = {
    "production": {
        "PS0Panel": "v5.2.1",
        "WeldController": "v3.8.0",
        "InverterFirmware": "v2.4.5",
        "HMI-Platform": "v4.1.0"
    },
    "customer_deployments": {
        "Customer-A-NA": {
            "PS0Panel": "v5.1.0",
            "WeldController": "v3.7.2",
            "InverterFirmware": "v2.4.5",
            "HMI-Platform": "v4.0.1"
        },
        "Customer-B-EU": {
            "PS0Panel": "v5.2.1",
            "WeldController": "v3.8.0",
            "InverterFirmware": "v2.4.3",
            "HMI-Platform": "v4.1.0"
        },
        "Customer-C-APAC": {
            "PS0Panel": "v4.9.5",
            "WeldController": "v3.6.1",
            "InverterFirmware": "v2.3.0",
            "HMI-Platform": "v3.8.2"
        }
    }
}

SOFTWARE_CHANGELOG = {
    "PS0Panel": {
        "v5.2.1": "Bug fixes for thermal management, improved HMI responsiveness",
        "v5.1.0": "Added new weld modes, enhanced diagnostics",
        "v4.9.5": "Legacy version - EOL support Dec 2026"
    },
    "WeldController": {
        "v3.8.0": "Improved arc stability, new parameter sets",
        "v3.7.2": "Bug fixes for pulse mode",
        "v3.6.1": "Legacy version - limited support"
    }
}

class SoftwareCapability:
    """Handle software version management and deployment tracking"""
    
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """Process software version queries"""
        
        # Search knowledge base
        kb_results = knowledge_base.get_capability_context(query, entities, max_results=2)
        
        # Determine query type
        if any(word in query.lower() for word in ['customer', 'deployed', 'site', 'field']):
            return self._customer_software_status(region, kb_results)
        elif any(word in query.lower() for word in ['upgrade', 'update', 'latest', 'newer']):
            return self._upgrade_recommendations(region, kb_results)
        elif any(word in query.lower() for word in ['production', 'current', 'available']):
            return self._production_software_status(kb_results)
        elif any(word in query.lower() for word in ['comparison', 'compare', 'diff', 'difference']):
            return self._compare_versions(region, kb_results)
        else:
            return self._general_software_guidance(kb_results)
    
    def _production_software_status(self, kb_results: List) -> str:
        """Show current production software versions"""
        response = """
## 💿 Production Software Versions

**Current Released Versions:**

"""
        for software, version in SOFTWARE_VERSIONS["production"].items():
            changelog = SOFTWARE_CHANGELOG.get(software, {}).get(version, "Latest stable release")
            response += f"**{software}**: `{version}`\n"
            response += f"   └─ {changelog}\n\n"
        
        response += """
---
**💡 Software Management:**
- All versions are validated and certified
- Update packages available on Product Care portal
- Release notes include compatibility matrix
"""
        if kb_results:
            response += f"\n\n**Engineering Notes:**\n{kb_results[0]['formatted_text']}"
        
        return response.strip()
    
    def _customer_software_status(self, region: Region, kb_results: List) -> str:
        """Show customer deployment software versions"""
        response = f"## 📍 Customer Software Deployments - {region.value}\n\n"
        
        production = SOFTWARE_VERSIONS["production"]
        
        for customer, versions in SOFTWARE_VERSIONS["customer_deployments"].items():
            # Filter by region if not Global
            if region.value != "Global":
                if region.value == "North America" and "-NA" not in customer:
                    continue
                elif region.value == "Europe" and "-EU" not in customer:
                    continue
                elif region.value == "Asia Pacific" and "-APAC" not in customer:
                    continue
            
            response += f"### {customer}\n\n"
            
            for software, customer_version in versions.items():
                prod_version = production[software]
                
                if customer_version == prod_version:
                    status = "✅ Up-to-date"
                elif self._is_older_version(customer_version, prod_version):
                    status = "⚠️ Update available"
                else:
                    status = "❓ Unknown status"
                
                response += f"- **{software}**: `{customer_version}` {status}\n"
            
            response += "\n"
        
        response += """
---
**💡 Recommendations:**
Review customers with outdated versions for potential upgrades.
"""
        
        return response.strip()
    
    def _upgrade_recommendations(self, region: Region, kb_results: List) -> str:
        """Provide upgrade recommendations"""
        response = f"## 🔄 Software Upgrade Recommendations - {region.value}\n\n"
        
        production = SOFTWARE_VERSIONS["production"]
        upgrades_needed = []
        
        for customer, versions in SOFTWARE_VERSIONS["customer_deployments"].items():
            # Filter by region
            if region.value != "Global":
                if region.value == "North America" and "-NA" not in customer:
                    continue
                elif region.value == "Europe" and "-EU" not in customer:
                    continue
                elif region.value == "Asia Pacific" and "-APAC" not in customer:
                    continue
            
            for software, customer_version in versions.items():
                prod_version = production[software]
                
                if customer_version != prod_version:
                    upgrades_needed.append({
                        "customer": customer,
                        "software": software,
                        "current": customer_version,
                        "target": prod_version
                    })
        
        if upgrades_needed:
            response += "**Recommended Upgrades:**\n\n"
            for upgrade in upgrades_needed:
                changelog = SOFTWARE_CHANGELOG.get(upgrade["software"], {}).get(upgrade["target"], "")
                response += f"🔸 **{upgrade['customer']}** - {upgrade['software']}\n"
                response += f"   Current: `{upgrade['current']}` → Target: `{upgrade['target']}`\n"
                if changelog:
                    response += f"   Benefits: {changelog}\n"
                response += "\n"
        else:
            response += "✅ All customers are on latest software versions!\n"
        
        response += """
---
**💡 Upgrade Process:**
1. Review release notes and compatibility
2. Schedule maintenance window with customer
3. Backup current configuration
4. Deploy update package
5. Validate functionality post-upgrade
6. Update deployment records
"""
        
        if kb_results:
            response += f"\n\n**Best Practices:**\n{kb_results[0]['formatted_text']}"
        
        return response.strip()
    
    def _compare_versions(self, region: Region, kb_results: List) -> str:
        """Compare production vs customer versions"""
        response = """
## 📊 Production vs. Customer Version Comparison

| Software | Production | Customer-A-NA | Customer-B-EU | Customer-C-APAC |
|----------|-----------|---------------|---------------|-----------------|
"""
        production = SOFTWARE_VERSIONS["production"]
        customers = SOFTWARE_VERSIONS["customer_deployments"]
        
        for software in production.keys():
            row = f"| **{software}** | `{production[software]}` |"
            
            for customer in ["Customer-A-NA", "Customer-B-EU", "Customer-C-APAC"]:
                version = customers[customer][software]
                if version == production[software]:
                    row += f" ✅ `{version}` |"
                else:
                    row += f" ⚠️ `{version}` |"
            
            response += row + "\n"
        
        response += """

**Legend:**
- ✅ = Matches production version
- ⚠️ = Outdated, upgrade recommended

---
**💡 Version Management:**
Maintain version parity across regions when possible for consistent support and troubleshooting.
"""
        
        return response.strip()
    
    def _general_software_guidance(self, kb_results: List) -> str:
        """General software management guidance"""
        response = """
## 💿 Software Version Management

**Key Activities:**

1. **Version Tracking**
   - Monitor production releases
   - Track customer deployments
   - Document version history

2. **Upgrade Planning**
   - Review release notes
   - Assess compatibility
   - Schedule deployments
   - Coordinate with customers

3. **Support Management**
   - EOL version notifications
   - Security patch tracking
   - Bug fix distribution

4. **Documentation**
   - Maintain version matrix
   - Update release notes
   - Track deployment history

**Available Commands:**
- "What software is in production?"
- "Show customer software versions"
- "What upgrades are needed?"
- "Compare production vs customer versions"

---
**💡 Best Practices:**
"""
        if kb_results:
            for kb in kb_results:
                response += f"\n{kb['formatted_text']}\n"
        
        return response.strip()
    
    def _is_older_version(self, current: str, target: str) -> bool:
        """Simple version comparison"""
        try:
            current_parts = [int(x) for x in current.replace('v', '').split('.')]
            target_parts = [int(x) for x in target.replace('v', '').split('.')]
            return current_parts < target_parts
        except:
            return False
