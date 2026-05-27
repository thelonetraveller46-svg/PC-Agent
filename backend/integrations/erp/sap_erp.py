"""
SAP ERP Connector — OData/REST API implementation.
Activate by setting in .env:
    INTEGRATION_MODE=live
    ERP_CONNECTOR=sap
    SAP_BASE_URL=https://erp.esab.com/odata/v4
    SAP_CLIENT=100
    SAP_USERNAME=...
    SAP_PASSWORD=...
"""
import httpx
from typing import Optional
from backend.integrations.base import ERPConnector, InventoryRecord, PurchaseOrder
from backend.config import settings


class SAPERPConnector(ERPConnector):
    def __init__(self):
        self._base = settings.SAP_BASE_URL.rstrip("/")
        self._auth = (settings.SAP_USERNAME, settings.SAP_PASSWORD)
        self._params = {"sap-client": settings.SAP_CLIENT}

    def connector_name(self) -> str:
        return f"SAP ERP ({self._base})"

    def is_live(self) -> bool:
        return True

    def _get(self, path: str, params: dict = None) -> dict:
        all_params = {**self._params, **(params or {}), "$format": "json"}
        with httpx.Client(auth=self._auth, timeout=15.0) as client:
            r = client.get(f"{self._base}{path}", params=all_params)
            r.raise_for_status()
            return r.json()

    def get_inventory(self, part_id: str) -> Optional[InventoryRecord]:
        """
        SAP MM OData: GET /MaterialStockSet?$filter=Material eq '{part_id}'
        Returns: MFRSStock, ReservedQuantity, Plant, StorageLocation, etc.
        """
        try:
            data = self._get(
                "/MaterialStockSet",
                {"$filter": f"Material eq '{part_id}'", "$top": "1"},
            )
            results = data.get("d", {}).get("results", [])
            if not results:
                return None
            r = results[0]
            total = float(r.get("UnrestrictedStock", 0))
            reserved = float(r.get("ReservedStock", 0))
            return InventoryRecord(
                part_id=part_id,
                part_name=r.get("MaterialDescription", ""),
                stock_qty=int(total),
                reserved_qty=int(reserved),
                available_qty=int(total - reserved),
                warehouse=r.get("Plant", ""),
                currency=r.get("Currency", "USD"),
                unit_price=float(r.get("MovingAveragePrice", 0)),
                source="sap",
            )
        except Exception:
            return None

    def get_open_purchase_orders(self, part_id: str) -> list[PurchaseOrder]:
        """SAP MM OData: GET /PurchaseOrderSet?$filter=Material eq '{part_id}' and POStatus ne 'CLOSED'"""
        try:
            data = self._get(
                "/PurchaseOrderSet",
                {"$filter": f"Material eq '{part_id}' and POStatus ne 'CLOSED'"},
            )
            return [
                PurchaseOrder(
                    po_number=r.get("PurchaseOrder", ""),
                    part_id=part_id,
                    quantity=int(float(r.get("OrderQuantity", 0))),
                    supplier=r.get("Vendor", ""),
                    expected_date=r.get("DeliveryDate"),
                    status=r.get("POStatus", "Open"),
                )
                for r in data.get("d", {}).get("results", [])
            ]
        except Exception:
            return []

    def get_supplier_info(self, part_id: str) -> dict:
        """SAP MM: GET /InfoRecordSet?$filter=Material eq '{part_id}'&$top=1"""
        try:
            data = self._get(
                "/InfoRecordSet",
                {"$filter": f"Material eq '{part_id}'", "$top": "1"},
            )
            results = data.get("d", {}).get("results", [])
            if not results:
                return {}
            r = results[0]
            return {
                "name": r.get("VendorName", ""),
                "account": r.get("Vendor", ""),
                "lead_time_days": int(r.get("PlannedDeliveryTime", 0)),
                "contact": r.get("VendorContact", ""),
            }
        except Exception:
            return {}
