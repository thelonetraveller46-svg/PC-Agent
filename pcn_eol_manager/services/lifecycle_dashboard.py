import pandas as pd
from datetime import datetime
from database import get_db
from models.component import Component
from models.pcn_record import PCNRecord

def generate_dashboard_stats():
    db = next(get_db())
    try:
        total_active = db.query(Component).filter(Component.current_lifecycle_status == 'Active').count()
        pcn_open = db.query(Component).filter(Component.current_lifecycle_status == 'PCN').count()
        eol_unresolved = db.query(Component).filter(Component.current_lifecycle_status == 'EOL').count()
        
        # Overdue PCNs
        today = datetime.now().date()
        overdue_pcns = db.query(PCNRecord).filter(
            PCNRecord.status == 'Open',
            PCNRecord.effective_date < today
        ).count()
        
        return {
            "Total Active Components": total_active,
            "Components with Open PCNs": pcn_open,
            "EOL Components (Unresolved)": eol_unresolved,
            "Overdue PCNs (Past Effective Date)": overdue_pcns
        }
    finally:
        db.close()

def export_dashboard_to_csv(output_path: str):
    stats = generate_dashboard_stats()
    df = pd.DataFrame(list(stats.items()), columns=['Metric', 'Value'])
    df.to_csv(output_path, index=False)
    return output_path
