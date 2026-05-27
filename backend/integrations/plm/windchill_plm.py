"""
Windchill PLM Connector — Live REST API stub.
Activate with PLM_CONNECTOR=windchill in .env.
"""
from typing import Optional
from backend.integrations.base import PLMConnector, PartLifecycle, BOMEntry


class WindchillPLMConnector(PLMConnector):
    """PTC Windchill REST connector — implement _get() using Windchill OData REST API."""

    def connector_name(self) -> str:
        return "PTC Windchill PLM"

    def is_live(self) -> bool:
        return True

    def get_part_lifecycle(self, part_id: str) -> Optional[PartLifecycle]:
        raise NotImplementedError("Windchill connector: configure endpoint and implement _get()")

    def get_bom(self, product_id: str, revision: str = "latest") -> list[BOMEntry]:
        raise NotImplementedError("Windchill connector: configure BOM endpoint")

    def search_parts(self, keyword: str, limit: int = 10) -> list[PartLifecycle]:
        raise NotImplementedError("Windchill connector: configure search endpoint")
