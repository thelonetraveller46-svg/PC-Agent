import csv
from datetime import datetime
from database import get_db
from models.pcn_record import PCNRecord
from models.component import Component
from services.notification_engine import notify_stakeholders
from services.audit_logger import log_action

def ingest_pcn_from_csv(file_path: str):
    """
    Ingest PCN records from a CSV file.
    Validates required fields per JEDEC J-STD-046 format.
    """
    db = next(get_db())
    imported_count = 0
    try:
        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Basic validation
                required_fields = ['pcn_id', 'part_number', 'pcn_type']
                if not all(field in row for field in required_fields):
                    print(f"Skipping row missing required fields: {row}")
                    continue
                    
                # Check if exists
                existing = db.query(PCNRecord).filter(PCNRecord.pcn_id == row['pcn_id']).first()
                if existing:
                    print(f"PCN {row['pcn_id']} already exists. Skipping.")
                    continue
                
                # Parse dates
                date_received = datetime.strptime(row.get('date_received', '2026-01-01'), '%Y-%m-%d').date() if row.get('date_received') else None
                effective_date = datetime.strptime(row.get('effective_date', '2026-12-31'), '%Y-%m-%d').date() if row.get('effective_date') else None

                pcn = PCNRecord(
                    pcn_id=row['pcn_id'],
                    part_number=row['part_number'],
                    manufacturer=row.get('manufacturer', ''),
                    pcn_type=row['pcn_type'],
                    date_received=date_received,
                    effective_date=effective_date,
                    description=row.get('description', ''),
                    impact_area=row.get('impact_area', 'Both'),
                    severity=row.get('severity', 'Medium'),
                    status='Open',
                    assigned_to=row.get('assigned_to', '')
                )
                
                db.add(pcn)
                db.flush() # To get standard ID if needed
                
                # Log audit
                log_action(db, "System", "CREATE", pcn.pcn_id, None, f"Created PCN from CSV import: {pcn.pcn_type}")
                
                # Update component status if it exists
                comp = db.query(Component).filter(Component.part_number == row['part_number']).first()
                if comp:
                    comp.current_lifecycle_status = "EOL" if row['pcn_type'] == "Discontinuance" else "PCN"
                
                # Trigger notification if Critical/High
                if pcn.severity in ['Critical', 'High']:
                    notify_stakeholders(pcn.pcn_id, pcn.part_number, pcn.effective_date, pcn.assigned_to)

                imported_count += 1
                
        db.commit()
        return imported_count
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()
