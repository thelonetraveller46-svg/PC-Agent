"""Mock Quality Connector — realistic ticket data for pilot testing."""
import uuid
from typing import Optional
from datetime import datetime
from backend.integrations.base import QualityConnector, QualityTicket

_TICKETS: dict[str, QualityTicket] = {
    "QT-0001": QualityTicket("QT-0001", "IGBT Thermal Shutdown - Aristo 5000i", "Repeated IGBT module thermal shutdown above 80% duty cycle in high-ambient environments.", "High", "In Progress", "ilamparithi.b@esab.co.in", "Aristo Mig 5000i", "Asia Pacific", "2026-03-10T09:00:00", source="mock"),
    "QT-0002": QualityTicket("QT-0002", "Gate Driver Failure - Renegade 500", "Three field returns of gate driver IC failure within first 500h of operation.", "Critical", "Open", "ilamparithi.b@esab.co.in", "Renegade 500", "Europe", "2026-04-01T14:30:00", source="mock"),
    "QT-0003": QualityTicket("QT-0003", "HMI Panel Unresponsive", "Panel freezes on weld parameter screen under high EMC environments.", "Medium", "Resolved", "Product Care Team", "Aristo Mig 5000i", "North America", "2026-02-20T11:15:00", source="mock"),
}


class MockQualityConnector(QualityConnector):
    def connector_name(self) -> str:
        return "Mock Quality System"

    def is_live(self) -> bool:
        return False

    def get_open_tickets(self, product: Optional[str] = None, region: Optional[str] = None) -> list[QualityTicket]:
        results = [t for t in _TICKETS.values() if t.status not in ("Resolved", "Closed")]
        if product:
            results = [t for t in results if product.lower() in t.product.lower()]
        if region:
            results = [t for t in results if region.lower() in t.region.lower()]
        return results

    def get_ticket(self, ticket_id: str) -> Optional[QualityTicket]:
        return _TICKETS.get(ticket_id)

    def create_ticket(self, title: str, description: str, product: str, region: str,
                      priority: str = "Medium", assignee: str = "Product Care Team") -> QualityTicket:
        ticket_id = f"QT-{str(uuid.uuid4())[:4].upper()}"
        ticket = QualityTicket(
            ticket_id=ticket_id,
            title=title,
            description=description,
            priority=priority,
            status="Open",
            assignee=assignee,
            product=product,
            region=region,
            created_at=datetime.utcnow().isoformat(),
            source="mock",
        )
        _TICKETS[ticket_id] = ticket
        return ticket

    def update_ticket_status(self, ticket_id: str, status: str) -> bool:
        if ticket_id in _TICKETS:
            _TICKETS[ticket_id].status = status
            return True
        return False
