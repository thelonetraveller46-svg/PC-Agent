import argparse
import sys
import os
import pandas as pd
from database import init_db, get_db
from models.component import Component
from models.bom import BOM
from models.pcn_record import PCNRecord
from services.pcn_ingestion import ingest_pcn_from_csv
from services.bom_impact_analyzer import get_affected_boms
from services.lifecycle_dashboard import generate_dashboard_stats, export_dashboard_to_csv
from services.audit_logger import log_action

def setup_mock_db():
    init_db()
    db = next(get_db())
    # Import BOMs if empty
    if db.query(BOM).count() == 0:
        print("Initializing database with sample BOMs...")
        df = pd.read_csv("sample_data/sample_bom.csv")
        
        # Local cache to prevent duplicate uncommitted objects
        comp_cache = {}
        bom_cache = {}
        
        for _, row in df.iterrows():
            part_number = row['part_number']
            if part_number not in comp_cache:
                comp = db.query(Component).filter(Component.part_number == part_number).first()
                if not comp:
                    comp = Component(
                        part_number=part_number,
                        manufacturer=row['manufacturer'],
                        description=row['description'],
                        category=row['category']
                    )
                    db.add(comp)
                comp_cache[part_number] = comp
            else:
                comp = comp_cache[part_number]
            
            bom_id = row['bom_id']
            if bom_id not in bom_cache:
                bom = db.query(BOM).filter(BOM.bom_id == bom_id).first()
                if not bom:
                    bom = BOM(bom_id=bom_id, product_name=row['product_name'], product_version=str(row['product_version']))
                    db.add(bom)
                bom_cache[bom_id] = bom
            else:
                bom = bom_cache[bom_id]
            
            if comp not in bom.components:
                bom.components.append(comp)
        db.commit()
    db.close()

def main():
    parser = argparse.ArgumentParser(description="PCN/EOL Management System CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init DB
    parser_init = subparsers.add_parser("init", help="Initialize database and load sample BOM")
    
    # ingest
    parser_ingest = subparsers.add_parser("ingest", help="Ingest PCN records from CSV")
    parser_ingest.add_argument("--file", required=True, help="Path to CSV file")

    # analyze
    parser_analyze = subparsers.add_parser("analyze", help="Analyze BOM impact for a part number")
    parser_analyze.add_argument("--part", required=True, help="Part number to analyze")

    # dashboard
    parser_dashboard = subparsers.add_parser("dashboard", help="View lifecycle dashboard summary")
    
    # resolve
    parser_resolve = subparsers.add_parser("resolve", help="Resolve a PCN")
    parser_resolve.add_argument("--pcn-id", required=True, help="PCN ID to resolve")
    parser_resolve.add_argument("--alt-part", required=True, help="Alternative part number")
    parser_resolve.add_argument("--notes", required=True, help="Resolution notes")

    args = parser.parse_args()

    if args.command == "init":
        setup_mock_db()
        print("Database initialized successfully.")
        
    elif args.command == "ingest":
        setup_mock_db()
        try:
            count = ingest_pcn_from_csv(args.file)
            print(f"\n✅ Successfully ingested {count} PCN records from {args.file}")
        except Exception as e:
            print(f"Error ingesting PCN: {str(e)}")
            
    elif args.command == "analyze":
        setup_mock_db()
        affected = get_affected_boms(args.part)
        print(f"\n🔍 BOM Impact Analysis for {args.part}:")
        if not affected:
            print("  No affected products found.")
        else:
            for b in affected:
                print(f"  - [{b['bom_id']}] {b['product_name']} (v{b['product_version']})")
                
    elif args.command == "dashboard":
        setup_mock_db()
        stats = generate_dashboard_stats()
        print("\n📊 Lifecycle Dashboard Summary:")
        for k, v in stats.items():
            print(f"  {k}: {v}")
        
        out_file = "dashboard_export.csv"
        export_dashboard_to_csv(out_file)
        print(f"\n💾 Exported detailed dashboard to {out_file}")

    elif args.command == "resolve":
        setup_mock_db()
        db = next(get_db())
        pcn = db.query(PCNRecord).filter(PCNRecord.pcn_id == args.pcn_id).first()
        if not pcn:
            print(f"❌ PCN {args.pcn_id} not found.")
            return

        old_val = {"status": pcn.status, "alt_part": pcn.alternative_part_number, "notes": pcn.resolution_notes}
        pcn.status = "Resolved"
        pcn.alternative_part_number = args.alt_part
        pcn.resolution_notes = args.notes
        new_val = {"status": pcn.status, "alt_part": pcn.alternative_part_number, "notes": pcn.resolution_notes}

        # Also update component status if needed
        comp = db.query(Component).filter(Component.part_number == pcn.part_number).first()
        if comp:
            comp.current_lifecycle_status = "Active"  # Or 'Migrated'

        log_action(db, "System/CLI", "UPDATE", pcn.pcn_id, old_val, new_val)
        db.commit()
        db.close()
        print(f"\n✅ PCN {args.pcn_id} marked as Resolved.")
        print(f"  Alternative: {args.alt_part}\n  Notes: {args.notes}")

    else:
        parser.print_help()

if __name__ == "__main__":
    # Add project root to python path to avoid import errors
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    main()
