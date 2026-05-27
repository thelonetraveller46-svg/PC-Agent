"""
Jira Quality Connector — REST API stub.
Activate with QUALITY_CONNECTOR=jira in .env.
"""
from typing import Optional
from backend.integrations.base import QualityConnector, QualityTicket


class JiraQualityConnector(QualityConnector):
    def connector_name(self) -> str:
        return "Jira"

    def is_live(self) -> bool:
        return True

    def get_open_tickets(self, product=None, region=None) -> list[QualityTicket]:
        raise NotImplementedError("Jira connector: implement using Jira REST API v3")

    def get_ticket(self, ticket_id: str) -> Optional[QualityTicket]:
        raise NotImplementedError("Jira connector: GET /rest/api/3/issue/{ticket_id}")

    def create_ticket(self, title, description, product, region, priority="Medium", assignee="Product Care Team") -> QualityTicket:
        raise NotImplementedError("Jira connector: POST /rest/api/3/issue")

    def update_ticket_status(self, ticket_id: str, status: str) -> bool:
        raise NotImplementedError("Jira connector: POST /rest/api/3/issue/{id}/transitions")
