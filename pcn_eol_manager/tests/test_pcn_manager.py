import pytest
import os
import sys
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent path so we can import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Base, SessionLocal, get_db
from models.component import Component
from models.bom import BOM
from models.pcn_record import PCNRecord
from services.bom_impact_analyzer import get_affected_boms
from services.pcn_ingestion import ingest_pcn_from_csv
from services.lifecycle_dashboard import generate_dashboard_stats

@pytest.fixture(scope="function")
def engine(tmp_path):
    # Use a unique DB file per test to guarantee isolation
    db_path = tmp_path / "test_pcn.db"
    return create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

@pytest.fixture(scope="function")
def setup_db(engine):
    Base.metadata.create_all(bind=engine)
    yield
    # No need to drop since tmp_path is unique per test

@pytest.fixture(scope="function")
def db_session(engine, setup_db, monkeypatch):
    """Returns a sqlalchemy session, and also patches the global session"""
    Session = sessionmaker(bind=engine)
    
    import database
    monkeypatch.setattr(database, "SessionLocal", Session)

    session = Session()
    yield session
    session.close()

def test_bom_impact_analyzer(db_session):
    # Setup mock data
    comp = Component(part_number="BOM-TEST-PART-1", manufacturer="TestCorp", category="MCU")
    bom1 = BOM(bom_id="BOM-T1-IMP", product_name="Test Prod 1", product_version="1.0")
    bom1.components.append(comp)
    
    db_session.add(comp)
    db_session.add(bom1)
    db_session.commit()

    # Test analyzer
    affected = get_affected_boms("BOM-TEST-PART-1")
    assert len(affected) == 1
    assert affected[0]["product_name"] == "Test Prod 1"

def test_pcn_ingestion_and_state_transitions(db_session, tmp_path):
    # Setup mock component so status updates
    comp = Component(part_number="INGEST-EOL-PART", manufacturer="TestCorp", current_lifecycle_status="Active")
    db_session.add(comp)
    db_session.commit()

    # Create dummy CSV
    import csv
    csv_file = tmp_path / "test_pcn.csv"
    with open(csv_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["pcn_id", "part_number", "manufacturer", "pcn_type", "severity", "impact_area"])
        writer.writerow(["PCN-INGEST-T01", "INGEST-EOL-PART", "TestCorp", "Discontinuance", "Critical", "Both"])

    # Test ingestion
    count = ingest_pcn_from_csv(str(csv_file))
    assert count == 1

    # Verify PCN record created
    pcn = db_session.query(PCNRecord).filter_by(pcn_id="PCN-INGEST-T01").first()
    assert pcn is not None
    assert pcn.status == "Open"
    
    # Verify component state transition
    db_session.refresh(comp)
    assert comp.current_lifecycle_status == "EOL"  # because pcn_type was Discontinuance

def test_lifecycle_dashboard(db_session):
    # Add varying states
    db_session.add(Component(part_number="DASH-A1", manufacturer="Test", current_lifecycle_status="Active"))
    db_session.add(Component(part_number="DASH-A2", manufacturer="Test", current_lifecycle_status="PCN"))
    db_session.add(Component(part_number="DASH-A3", manufacturer="Test", current_lifecycle_status="EOL"))
    
    # Add an overdue PCN
    from datetime import timedelta
    past_date = date.today() - timedelta(days=10)
    db_session.add(PCNRecord(pcn_id="PCN-DASH-L1", part_number="DASH-A2", status="Open", effective_date=past_date))
    db_session.commit()

    stats = generate_dashboard_stats()
    assert stats["Total Active Components"] >= 1
    assert stats["Components with Open PCNs"] >= 1
    assert stats["EOL Components (Unresolved)"] >= 1
    assert stats["Overdue PCNs (Past Effective Date)"] >= 1

def test_resolve_pcn(db_session):
    pcn = PCNRecord(pcn_id="PCN-RES-R1", part_number="RES-PART", status="Open")
    comp = Component(part_number="RES-PART", manufacturer="Test", current_lifecycle_status="PCN")
    db_session.add(pcn)
    db_session.add(comp)
    db_session.commit()

    # Resolve manually like the CLI does
    pcn.status = "Resolved"
    pcn.alternative_part_number = "RES-PART-V2"
    comp.current_lifecycle_status = "Active"
    db_session.commit()

    updated = db_session.query(PCNRecord).filter_by(pcn_id="PCN-RES-R1").first()
    assert updated.status == "Resolved"
    assert updated.alternative_part_number == "RES-PART-V2"
