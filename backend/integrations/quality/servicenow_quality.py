"""
ServiceNow Quality Connector — REST API implementation.
Activate with QUALITY_CONNECTOR=servicenow in .env.
"""
import httpx
import uuid
from typing import Optional
from datetime import datetime
from backend.integrations.base import QualityConnector, QualityTicket
from backend.config import settings


class ServiceNowQualityConnector(QualityConnector):
    def __init__(self):
        self._base = settings.SERVICENOW_URL.rstrip("/") + "/api/now"
        self._auth = (settings.SERVICENOW_USER, settings.SERVICENOW_PASSWORD)
        self._headers = {"Accept": "application/json", "Content-Type": "application/json"}

    def connector_name(self) -> str:
        return f"ServiceNow ({settings.SERVICENOW_URL})"

    def is_live(self) -> bool:
        return True

    def _get(self, path: str, params: dict = None) -> dict:
        with httpx.Client(auth=self._auth, headers=self._headers, timeout=15.0) as client:
            r = client.get(f"{self._base}{path}", params=params)
            r.raise_for_status()
            return r.json()

    def _post(self, path: str, body: dict) -> dict:
        with httpx.Client(auth=self._auth, headers=self._headers, timeout=15.0) as client:
            r = client.post(f"{self._base}{path}", json=body)
            r.raise_for_status()
            return r.json()

    def _patch(self, path: str, body: dict) -> dict:
        with httpx.Client(auth=self._auth, headers=self._headers, timeout=15.0) as client:
            r = client.patch(f"{self._base}{path}", json=body)
            r.raise_for_status()
            return r.json()

    def _to_ticket(self, r: dict) -> QualityTicket:
        priority_map = {"1": "Critical", "2": "High", "3": "Medium", "4": "Low"}
        state_map = {"1": "Open", "2": "In Progress", "6": "Resolved", "7": "Closed"}
        return QualityTicket(
            ticket_id=r.get("number", ""),
            title=r.get("short_description", ""),
            description=r.get("description", ""),
            priority=priority_map.get(r.get("priority", "3"), "Medium"),
            status=state_map.get(r.get("state", "1"), "Open"),
            assignee=r.get("assigned_to", {}).get("display_value", "") if isinstance(r.get("assigned_to"), dict) else str(r.get("assigned_to", "")),
            product=r.get("u_product", ""),
            region=r.get("u_region", ""),
            created_at=r.get("sys_created_on", ""),
            url=f"{settings.SERVICENOW_URL}/incident.do?number={r.get('number','')}",
            source="servicenow",
        )

    def get_open_tickets(self, product: Optional[str] = None, region: Optional[str] = None) -> list[QualityTicket]:
        q = "active=true^state!=6^state!=7"
        if product:
            q += f"^u_product={product}"
        if region:
            q += f"^u_region={region}"
        try:
            data = self._get("/table/incident", {"sysparm_query": q, "sysparm_limit": "50"})
            return [self._to_ticket(r) for r in data.get("result", [])]
        except Exception:
            return []

    def get_ticket(self, ticket_id: str) -> Optional[QualityTicket]:
        try:
            data = self._get("/table/incident", {"sysparm_query": f"number={ticket_id}", "sysparm_limit": "1"})
            results = data.get("result", [])
            return self._to_ticket(results[0]) if results else None
        except Exception:
            return None

    def create_ticket(self, title: str, description: str, product: str, region: str,
                      priority: str = "Medium", assignee: str = "Product Care Team") -> QualityTicket:
        prio_map = {"Critical": "1", "High": "2", "Medium": "3", "Low": "4"}
        body = {
            "short_description": title,
            "description": description,
            "u_product": product,
            "u_region": region,
            "priority": prio_map.get(priority, "3"),
            "category": "Product Care",
        }
        try:
            data = self._post("/table/incident", body)
            return self._to_ticket(data.get("result", {}))
        except Exception:
            # Fallback — return a local stub so upstream code never crashes
            return QualityTicket(
                ticket_id=f"SN-{uuid.uuid4().hex[:6].upper()}",
                title=title, description=description, priority=priority,
                status="Open", assignee=assignee, product=product, region=region,
                created_at=datetime.utcnow().isoformat(), source="servicenow-error",
            )

    def update_ticket_status(self, ticket_id: str, status: str) -> bool:
        state_map = {"Open": "1", "In Progress": "2", "Resolved": "6", "Closed": "7"}
        try:
            data = self._get("/table/incident", {"sysparm_query": f"number={ticket_id}", "sysparm_limit": "1"})
            sys_id = data["result"][0]["sys_id"]
            self._patch(f"/table/incident/{sys_id}", {"state": state_map.get(status, "1")})
            return True
        except Exception:
            return False
