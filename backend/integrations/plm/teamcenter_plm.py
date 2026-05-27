"""
Teamcenter PLM Connector — Live REST API implementation.
Activate by setting in .env:
    INTEGRATION_MODE=live
    PLM_CONNECTOR=teamcenter
    PLM_URL=https://plm.esab.com/api
    PLM_TOKEN=<bearer-token>
"""
import httpx
from typing import Optional
from backend.integrations.base import PLMConnector, PartLifecycle, BOMEntry
from backend.config import settings


class TeamcenterPLMConnector(PLMConnector):
    def __init__(self):
        self._base = settings.PLM_URL.rstrip("/")
        self._headers = {
            "Authorization": f"Bearer {settings.PLM_TOKEN}",
            "Accept": "application/json",
        }

    def connector_name(self) -> str:
        return f"Teamcenter PLM ({self._base})"

    def is_live(self) -> bool:
        return True

    def _get(self, path: str) -> dict:
        with httpx.Client(headers=self._headers, timeout=15.0) as client:
            r = client.get(f"{self._base}{path}")
            r.raise_for_status()
            return r.json()

    def get_part_lifecycle(self, part_id: str) -> Optional[PartLifecycle]:
        """
        Teamcenter REST: GET /parts/{part_id}/lifecycle
        Response shape expected:
            {
              "partId": "...", "name": "...", "lifecycleStatus": "Active|NRND|Obsolete",
              "manufacturer": "...", "lastTimeBuy": "YYYY-MM-DD", "alternates": [...]
            }
        """
        try:
            data = self._get(f"/parts/{part_id}/lifecycle")
            return PartLifecycle(
                part_id=data.get("partId", part_id),
                part_name=data.get("name", ""),
                lifecycle_status=data.get("lifecycleStatus", "Unknown"),
                manufacturer=data.get("manufacturer", ""),
                last_time_buy=data.get("lastTimeBuy"),
                alternates=data.get("alternates", []),
                source="teamcenter",
            )
        except Exception:
            return None

    def get_bom(self, product_id: str, revision: str = "latest") -> list[BOMEntry]:
        """GET /products/{product_id}/bom?revision={revision}"""
        try:
            data = self._get(f"/products/{product_id}/bom?revision={revision}")
            return [
                BOMEntry(
                    part_id=item.get("partId", ""),
                    part_name=item.get("name", ""),
                    quantity=int(item.get("quantity", 1)),
                    unit=item.get("unit", "EA"),
                    level=int(item.get("level", 1)),
                )
                for item in data.get("items", [])
            ]
        except Exception:
            return []

    def search_parts(self, keyword: str, limit: int = 10) -> list[PartLifecycle]:
        """GET /parts/search?q={keyword}&limit={limit}"""
        try:
            data = self._get(f"/parts/search?q={keyword}&limit={limit}")
            return [
                PartLifecycle(
                    part_id=item.get("partId", ""),
                    part_name=item.get("name", ""),
                    lifecycle_status=item.get("lifecycleStatus", "Unknown"),
                    manufacturer=item.get("manufacturer", ""),
                    last_time_buy=item.get("lastTimeBuy"),
                    alternates=item.get("alternates", []),
                    source="teamcenter",
                )
                for item in data.get("results", [])
            ]
        except Exception:
            return []
