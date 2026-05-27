"""Mock PLM Connector — realistic in-memory data for pilot testing."""
from typing import Optional
from backend.integrations.base import PLMConnector, PartLifecycle, BOMEntry

_PARTS: dict[str, PartLifecycle] = {
    "COMP-2001": PartLifecycle("COMP-2001", "IGBT Module 1200V/100A", "Obsolete", "Infineon", "2024-06-30", ["COMP-2001-ALT", "COMP-2089"], source="mock"),
    "COMP-2001-ALT": PartLifecycle("COMP-2001-ALT", "IGBT Module 1200V/100A (Rev B)", "Active", "Infineon", None, [], source="mock"),
    "COMP-2089": PartLifecycle("COMP-2089", "IGBT Module 1200V/120A", "Active", "ON Semiconductor", None, [], source="mock"),
    "COMP-3001": PartLifecycle("COMP-3001", "Gate Driver IC 2ED020I12", "NRND", "Infineon", "2025-03-01", ["COMP-3002"], source="mock"),
    "COMP-3002": PartLifecycle("COMP-3002", "Gate Driver IC 2EDB7259K", "Active", "Infineon", None, [], source="mock"),
    "COMP-1001": PartLifecycle("COMP-1001", "Film Capacitor 10uF 630V", "Active", "WIMA", None, [], source="mock"),
    "COMP-4001": PartLifecycle("COMP-4001", "Current Sensor Hall Effect 200A", "Active", "LEM", None, [], source="mock"),
    "COMP-5001": PartLifecycle("COMP-5001", "DSP Controller TMS320F28379D", "Active", "Texas Instruments", None, [], source="mock"),
}

_BOMS: dict[str, list[BOMEntry]] = {
    "ARISTO-MIG-5000i": [
        BOMEntry("COMP-2001", "IGBT Module 1200V/100A", 6, "EA", 2),
        BOMEntry("COMP-3001", "Gate Driver IC", 6, "EA", 2),
        BOMEntry("COMP-1001", "Film Capacitor 10uF 630V", 24, "EA", 2),
        BOMEntry("COMP-4001", "Current Sensor 200A", 2, "EA", 2),
        BOMEntry("COMP-5001", "DSP Controller", 1, "EA", 2),
    ],
    "RENEGADE-500": [
        BOMEntry("COMP-2089", "IGBT Module 1200V/120A", 4, "EA", 2),
        BOMEntry("COMP-3002", "Gate Driver IC (Rev B)", 4, "EA", 2),
        BOMEntry("COMP-1001", "Film Capacitor 10uF 630V", 16, "EA", 2),
        BOMEntry("COMP-5001", "DSP Controller", 1, "EA", 2),
    ],
}


class MockPLMConnector(PLMConnector):
    def connector_name(self) -> str:
        return "Mock PLM"

    def is_live(self) -> bool:
        return False

    def get_part_lifecycle(self, part_id: str) -> Optional[PartLifecycle]:
        return _PARTS.get(part_id.upper())

    def get_bom(self, product_id: str, revision: str = "latest") -> list[BOMEntry]:
        return _BOMS.get(product_id.upper(), [])

    def search_parts(self, keyword: str, limit: int = 10) -> list[PartLifecycle]:
        kw = keyword.lower()
        results = [p for p in _PARTS.values() if kw in p.part_name.lower() or kw in p.part_id.lower()]
        return results[:limit]
