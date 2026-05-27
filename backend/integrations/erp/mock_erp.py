"""Mock ERP Connector — realistic inventory and PO data for pilot testing."""
from typing import Optional
from backend.integrations.base import ERPConnector, InventoryRecord, PurchaseOrder

_INVENTORY: dict[str, InventoryRecord] = {
    "COMP-2001": InventoryRecord("COMP-2001", "IGBT Module 1200V/100A", 0, 0, 0, "Chennai WH", "INR", 4800.0, "mock"),
    "COMP-2001-ALT": InventoryRecord("COMP-2001-ALT", "IGBT Module (Rev B)", 48, 12, 36, "Chennai WH", "INR", 5200.0, "mock"),
    "COMP-3001": InventoryRecord("COMP-3001", "Gate Driver 2ED020I12", 12, 0, 12, "Chennai WH", "INR", 850.0, "mock"),
    "COMP-3002": InventoryRecord("COMP-3002", "Gate Driver 2EDB7259K", 120, 30, 90, "Chennai WH", "INR", 920.0, "mock"),
    "COMP-1001": InventoryRecord("COMP-1001", "Film Cap 10uF 630V", 2400, 600, 1800, "Chennai WH", "INR", 120.0, "mock"),
    "COMP-4001": InventoryRecord("COMP-4001", "Current Sensor 200A", 85, 20, 65, "Chennai WH", "INR", 2300.0, "mock"),
    "COMP-5001": InventoryRecord("COMP-5001", "DSP Controller TMS320", 30, 10, 20, "Gothenburg WH", "SEK", 3200.0, "mock"),
}

_POS: dict[str, list[PurchaseOrder]] = {
    "COMP-2001-ALT": [
        PurchaseOrder("PO-2024-1001", "COMP-2001-ALT", 96, "Infineon Technologies AG", "2025-06-15", "Open"),
    ],
    "COMP-3002": [
        PurchaseOrder("PO-2024-1002", "COMP-3002", 240, "Infineon Technologies AG", "2025-05-30", "Confirmed"),
    ],
}

_SUPPLIERS: dict[str, dict] = {
    "COMP-2001": {"name": "Infineon Technologies AG", "account": "SUP-IT-001", "lead_time_days": 16, "contact": "supply@infineon.com"},
    "COMP-2001-ALT": {"name": "Infineon Technologies AG", "account": "SUP-IT-001", "lead_time_days": 16, "contact": "supply@infineon.com"},
    "COMP-3001": {"name": "Infineon Technologies AG", "account": "SUP-IT-001", "lead_time_days": 14, "contact": "supply@infineon.com"},
    "COMP-3002": {"name": "Infineon Technologies AG", "account": "SUP-IT-001", "lead_time_days": 14, "contact": "supply@infineon.com"},
    "COMP-1001": {"name": "WIMA GmbH", "account": "SUP-WI-001", "lead_time_days": 10, "contact": "orders@wima.de"},
    "COMP-4001": {"name": "LEM International SA", "account": "SUP-LM-001", "lead_time_days": 20, "contact": "lem.orders@lem.com"},
    "COMP-5001": {"name": "Texas Instruments", "account": "SUP-TI-001", "lead_time_days": 12, "contact": "ti-orders@ti.com"},
}


class MockERPConnector(ERPConnector):
    def connector_name(self) -> str:
        return "Mock ERP"

    def is_live(self) -> bool:
        return False

    def get_inventory(self, part_id: str) -> Optional[InventoryRecord]:
        return _INVENTORY.get(part_id.upper())

    def get_open_purchase_orders(self, part_id: str) -> list[PurchaseOrder]:
        return _POS.get(part_id.upper(), [])

    def get_supplier_info(self, part_id: str) -> dict:
        return _SUPPLIERS.get(part_id.upper(), {"name": "Unknown", "lead_time_days": "N/A"})
