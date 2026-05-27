"""
Mock data initialization for Product Care Agent
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.database import PCNDB, ComponentDB, FieldFailureDB
from datetime import datetime, timedelta
import random

async def initialize_mock_data(session: AsyncSession):
    """Initialize database with realistic mock data"""
    
    # Check if already initialized
    result = await session.execute(select(PCNDB))
    if result.scalars().first():
        print("Database already initialized with data")
        return
    
    print("Initializing mock data...")
    
    # Sample PCN data
    pcns = [
        PCNDB(
            pcn_id="PCN-12345",
            title="Capacitor Vendor Change - C1234",
            component_id="COMP-1001",
            component_name="Film Capacitor 10uF 630V",
            issue_date=datetime.now() - timedelta(days=30),
            effective_date=datetime.now() + timedelta(days=60),
            description="Manufacturing site change for film capacitor. New site has equivalent process qualifications. No electrical parameter changes.",
            impact_level="Medium",
            recommended_action="Perform delta testing: functional validation and thermal cycling. No recertification required for minor vendor change."
        ),
        PCNDB(
            pcn_id="PCN-12346",
            title="IGBT Module EOL Notice",
            component_id="COMP-2001",
            component_name="IGBT Module 1200V 300A",
            issue_date=datetime.now() - timedelta(days=15),
            effective_date=datetime.now() + timedelta(days=180),
            description="End-of-Life notice for IGBT module. Last time buy: 6 months. Recommended alternate: COMP-2003 (form-fit-function compatible).",
            impact_level="High",
            recommended_action="Evaluate COMP-2003 alternate. Perform full electrical validation and power cycling tests. Secure last-time-buy inventory."
        ),
        PCNDB(
            pcn_id="PCN-12347",
            title="Resistor Material Change",
            component_id="COMP-3005",
            component_name="Power Resistor 10 Ohm 50W",
            issue_date=datetime.now() - timedelta(days=45),
            effective_date=datetime.now() + timedelta(days=30),
            description="Change from wirewound to thick film technology. Improved thermal performance. Size and footprint unchanged.",
            impact_level="Low",
            recommended_action="Review thermal specifications. Perform basic functional testing. Update BOM documentation."
        ),
    ]
    
    # Sample component data
    components = [
        ComponentDB(
            component_id="COMP-1001",
            name="Film Capacitor 10uF 630V",
            category="Passive - Capacitor",
            manufacturer="TDK",
            lifecycle_status="Active",
            last_time_buy_date=None
        ),
        ComponentDB(
            component_id="COMP-2001",
            name="IGBT Module 1200V 300A",
            category="Power - IGBT",
            manufacturer="Infineon",
            lifecycle_status="Obsolete",
            last_time_buy_date=datetime.now() + timedelta(days=180)
        ),
        ComponentDB(
            component_id="COMP-2003",
            name="IGBT Module 1200V 350A",
            category="Power - IGBT",
            manufacturer="Infineon",
            lifecycle_status="Active",
            last_time_buy_date=None
        ),
        ComponentDB(
            component_id="COMP-3001",
            name="Gate Driver IC",
            category="IC - Driver",
            manufacturer="Texas Instruments",
            lifecycle_status="NRND",
            last_time_buy_date=datetime.now() + timedelta(days=365)
        ),
        ComponentDB(
            component_id="COMP-3005",
            name="Power Resistor 10 Ohm 50W",
            category="Passive - Resistor",
            manufacturer="Vishay",
            lifecycle_status="Active",
            last_time_buy_date=None
        ),
        ComponentDB(
            component_id="COMP-4001",
            name="MOSFET 650V 40A",
            category="Power - MOSFET",
            manufacturer="STMicroelectronics",
            lifecycle_status="Active",
            last_time_buy_date=None
        ),
    ]
    
    # Sample field failure data
    failures = [
        FieldFailureDB(
            failure_id="FAIL-001",
            product_id="PROD-WS500",
            component_id="COMP-2001",
            region="Europe",
            failure_date=datetime.now() - timedelta(days=20),
            description="Power module thermal shutdown during high-load operation. Unit returned from field after 2 years of service.",
            root_cause="Thermal interface material (TIM) degradation leading to insufficient heat dissipation.",
            is_repeat=True
        ),
        FieldFailureDB(
            failure_id="FAIL-002",
            product_id="PROD-WS500",
            component_id="COMP-2001",
            region="North America",
            failure_date=datetime.now() - timedelta(days=15),
            description="IGBT module failure, gate driver voltage out of specification. Field return after 18 months.",
            root_cause="Gate driver IC failure due to EMI susceptibility. Design review initiated.",
            is_repeat=True
        ),
        FieldFailureDB(
            failure_id="FAIL-003",
            product_id="PROD-INV200",
            component_id="COMP-1001",
            region="Asia Pacific",
            failure_date=datetime.now() - timedelta(days=10),
            description="DC link capacitor failure, open circuit. Field return after 3 years.",
            root_cause="End of life wear-out. Within expected lifetime for this application.",
            is_repeat=False
        ),
        FieldFailureDB(
            failure_id="FAIL-004",
            product_id="PROD-WS500",
            component_id="COMP-3001",
            region="Europe",
            failure_date=datetime.now() - timedelta(days=5),
            description="Gate driver malfunction causing erratic switching behavior.",
            root_cause="Under investigation. Suspected EMI/EMC issue.",
            is_repeat=False
        ),
    ]
    
    # Add all data to session
    session.add_all(pcns)
    session.add_all(components)
    session.add_all(failures)
    
    await session.commit()
    
    print(f"✅ Initialized database with:")
    print(f"   - {len(pcns)} PCN notices")
    print(f"   - {len(components)} components")
    print(f"   - {len(failures)} field failures")
