"""Integration layer package — factory for PLM, ERP, and Quality connectors."""
from backend.config import settings


def get_plm_connector():
    """Return the configured PLM connector instance."""
    mode = settings.PLM_CONNECTOR if settings.INTEGRATION_MODE == "live" else "mock"
    if mode == "teamcenter":
        from backend.integrations.plm.teamcenter_plm import TeamcenterPLMConnector
        return TeamcenterPLMConnector()
    if mode == "windchill":
        from backend.integrations.plm.windchill_plm import WindchillPLMConnector
        return WindchillPLMConnector()
    from backend.integrations.plm.mock_plm import MockPLMConnector
    return MockPLMConnector()


def get_erp_connector():
    """Return the configured ERP connector instance."""
    mode = settings.ERP_CONNECTOR if settings.INTEGRATION_MODE == "live" else "mock"
    if mode == "sap":
        from backend.integrations.erp.sap_erp import SAPERPConnector
        return SAPERPConnector()
    from backend.integrations.erp.mock_erp import MockERPConnector
    return MockERPConnector()


def get_quality_connector():
    """Return the configured Quality connector instance."""
    mode = settings.QUALITY_CONNECTOR if settings.INTEGRATION_MODE == "live" else "mock"
    if mode == "servicenow":
        from backend.integrations.quality.servicenow_quality import ServiceNowQualityConnector
        return ServiceNowQualityConnector()
    if mode == "jira":
        from backend.integrations.quality.jira_quality import JiraQualityConnector
        return JiraQualityConnector()
    from backend.integrations.quality.mock_quality import MockQualityConnector
    return MockQualityConnector()
