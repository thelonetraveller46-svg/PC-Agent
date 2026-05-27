from database import get_db
from models.bom import BOM
from models.component import Component

def get_affected_boms(part_number: str):
    """
    Given a part number, scan all BOMs and return a list of affected products.
    """
    db = next(get_db())
    try:
        # Find the component
        component = db.query(Component).filter(Component.part_number == part_number).first()
        if not component:
            return []
            
        # Get all BOMs that have this component
        affected_boms = []
        for bom in component.boms:
            affected_boms.append({
                "product_name": bom.product_name,
                "product_version": bom.product_version,
                "bom_id": bom.bom_id,
                "component": component.part_number
            })
        return affected_boms
    finally:
        db.close()
