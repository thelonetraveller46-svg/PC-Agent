"""
Integrations Router
GET  /api/integrations/status               — connector health & mode
GET  /api/integrations/plm/part/{part_id}   — live lifecycle look-up
GET  /api/integrations/plm/bom/{product_id} — bill of materials
GET  /api/integrations/erp/inventory/{part_id}         — stock levels
GET  /api/integrations/erp/orders/{part_id}            — open POs
GET  /api/integrations/quality/tickets                 — open tickets
POST /api/integrations/quality/tickets                 — create ticket
GET  /api/integrations/quality/tickets/{ticket_id}     — one ticket
PUT  /api/integrations/quality/tickets/{ticket_id}/status  — update status
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from backend.config import settings
from backend.integrations import get_plm_connector, get_erp_connector, get_quality_connector

router = APIRouter(prefix="/api/integrations", tags=["integrations"])


# ─── Status ──────────────────────────────────────────────────────────────────

@router.get("/status")
def integration_status():
    plm = get_plm_connector()
    erp = get_erp_connector()
    quality = get_quality_connector()
    return {
        "mode": settings.INTEGRATION_MODE,
        "timestamp": datetime.utcnow().isoformat(),
        "connectors": {
            "plm": {
                "name": plm.connector_name(),
                "live": plm.is_live(),
                "config_key": settings.PLM_CONNECTOR,
            },
            "erp": {
                "name": erp.connector_name(),
                "live": erp.is_live(),
                "config_key": settings.ERP_CONNECTOR,
            },
            "quality": {
                "name": quality.connector_name(),
                "live": quality.is_live(),
                "config_key": settings.QUALITY_CONNECTOR,
            },
        },
    }


# ─── PLM ─────────────────────────────────────────────────────────────────────

@router.get("/plm/part/{part_id}")
def plm_part_lifecycle(part_id: str):
    plm = get_plm_connector()
    result = plm.get_part_lifecycle(part_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Part '{part_id}' not found in PLM.")
    return {
        "part_id": result.part_id,
        "part_name": result.part_name,
        "lifecycle_status": result.lifecycle_status,
        "manufacturer": result.manufacturer,
        "last_time_buy": result.last_time_buy,
        "alternates": result.alternates,
        "source": result.source,
    }


@router.get("/plm/bom/{product_id}")
def plm_bom(product_id: str, revision: str = "latest"):
    plm = get_plm_connector()
    bom = plm.get_bom(product_id, revision)
    return {
        "product_id": product_id,
        "revision": revision,
        "item_count": len(bom),
        "items": [
            {"part_id": b.part_id, "part_name": b.part_name,
             "quantity": b.quantity, "unit": b.unit, "level": b.level}
            for b in bom
        ],
    }


@router.get("/plm/search")
def plm_search(q: str, limit: int = 10):
    plm = get_plm_connector()
    results = plm.search_parts(q, limit)
    return {"query": q, "count": len(results), "results": [
        {"part_id": r.part_id, "part_name": r.part_name,
         "lifecycle_status": r.lifecycle_status, "manufacturer": r.manufacturer}
        for r in results
    ]}


# ─── ERP ─────────────────────────────────────────────────────────────────────

@router.get("/erp/inventory/{part_id}")
def erp_inventory(part_id: str):
    erp = get_erp_connector()
    inv = erp.get_inventory(part_id)
    if not inv:
        raise HTTPException(status_code=404, detail=f"No inventory record for '{part_id}'.")
    return {
        "part_id": inv.part_id,
        "part_name": inv.part_name,
        "stock_qty": inv.stock_qty,
        "reserved_qty": inv.reserved_qty,
        "available_qty": inv.available_qty,
        "warehouse": inv.warehouse,
        "unit_price": inv.unit_price,
        "currency": inv.currency,
        "source": inv.source,
    }


@router.get("/erp/orders/{part_id}")
def erp_orders(part_id: str):
    erp = get_erp_connector()
    pos = erp.get_open_purchase_orders(part_id)
    return {
        "part_id": part_id,
        "order_count": len(pos),
        "orders": [
            {"po_number": p.po_number, "quantity": p.quantity,
             "supplier": p.supplier, "expected_date": p.expected_date,
             "status": p.status}
            for p in pos
        ],
    }


@router.get("/erp/supplier/{part_id}")
def erp_supplier(part_id: str):
    erp = get_erp_connector()
    return erp.get_supplier_info(part_id)


# ─── Quality ─────────────────────────────────────────────────────────────────

@router.get("/quality/tickets")
def quality_tickets(product: Optional[str] = None, region: Optional[str] = None):
    qc = get_quality_connector()
    tickets = qc.get_open_tickets(product, region)
    return {
        "count": len(tickets),
        "tickets": [
            {"ticket_id": t.ticket_id, "title": t.title, "priority": t.priority,
             "status": t.status, "assignee": t.assignee, "product": t.product,
             "region": t.region, "created_at": t.created_at, "url": t.url}
            for t in tickets
        ],
    }


class CreateTicketRequest(BaseModel):
    title: str
    description: str
    product: str
    region: str
    priority: str = "Medium"
    assignee: str = "Product Care Team"


@router.post("/quality/tickets")
def quality_create_ticket(payload: CreateTicketRequest):
    qc = get_quality_connector()
    ticket = qc.create_ticket(
        title=payload.title,
        description=payload.description,
        product=payload.product,
        region=payload.region,
        priority=payload.priority,
        assignee=payload.assignee,
    )
    return {
        "ticket_id": ticket.ticket_id,
        "title": ticket.title,
        "status": ticket.status,
        "url": ticket.url,
        "source": ticket.source,
        "message": f"Ticket {ticket.ticket_id} created successfully.",
    }


@router.get("/quality/tickets/{ticket_id}")
def quality_get_ticket(ticket_id: str):
    qc = get_quality_connector()
    ticket = qc.get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
    return {
        "ticket_id": ticket.ticket_id, "title": ticket.title,
        "description": ticket.description, "priority": ticket.priority,
        "status": ticket.status, "assignee": ticket.assignee,
        "product": ticket.product, "region": ticket.region,
        "created_at": ticket.created_at, "url": ticket.url,
    }


class UpdateStatusRequest(BaseModel):
    status: str


@router.put("/quality/tickets/{ticket_id}/status")
def quality_update_status(ticket_id: str, payload: UpdateStatusRequest):
    qc = get_quality_connector()
    ok = qc.update_ticket_status(ticket_id, payload.status)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
    return {"ticket_id": ticket_id, "new_status": payload.status, "updated": True}
