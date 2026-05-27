"""
Abstract base classes for all integration connectors.
All live connectors must implement these interfaces exactly.
"""
from abc import ABC, abstractmethod
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime


# ─── Shared data classes ──────────────────────────────────────────────────────

@dataclass
class PartLifecycle:
    part_id: str
    part_name: str
    lifecycle_status: str           # "Active" | "NRND" | "Obsolete" | "Unknown"
    manufacturer: str
    last_time_buy: Optional[str]    # ISO date string or None
    alternates: list = field(default_factory=list)
    source: str = "unknown"         # "plm" | "mock"


@dataclass
class BOMEntry:
    part_id: str
    part_name: str
    quantity: int
    unit: str
    level: int = 1


@dataclass
class InventoryRecord:
    part_id: str
    part_name: str
    stock_qty: int
    reserved_qty: int
    available_qty: int
    warehouse: str
    currency: str = "USD"
    unit_price: float = 0.0
    source: str = "unknown"


@dataclass
class PurchaseOrder:
    po_number: str
    part_id: str
    quantity: int
    supplier: str
    expected_date: Optional[str]
    status: str     # "Open" | "Confirmed" | "Delivered"


@dataclass
class QualityTicket:
    ticket_id: str
    title: str
    description: str
    priority: str      # "Low" | "Medium" | "High" | "Critical"
    status: str        # "Open" | "In Progress" | "Resolved" | "Closed"
    assignee: str
    product: str
    region: str
    created_at: str
    url: Optional[str] = None
    source: str = "unknown"


# ─── Abstract connectors ─────────────────────────────────────────────────────

class PLMConnector(ABC):
    """Abstract PLM connector interface."""

    @abstractmethod
    def get_part_lifecycle(self, part_id: str) -> Optional[PartLifecycle]:
        """Return lifecycle information for a part. Returns None if not found."""

    @abstractmethod
    def get_bom(self, product_id: str, revision: str = "latest") -> list[BOMEntry]:
        """Return the Bill of Materials for a product."""

    @abstractmethod
    def search_parts(self, keyword: str, limit: int = 10) -> list[PartLifecycle]:
        """Full-text part search. Returns up to `limit` results."""

    @abstractmethod
    def connector_name(self) -> str:
        """Human-readable connector identifier."""

    @abstractmethod
    def is_live(self) -> bool:
        """True if connecting to a real system, False for mock."""


class ERPConnector(ABC):
    """Abstract ERP connector interface."""

    @abstractmethod
    def get_inventory(self, part_id: str) -> Optional[InventoryRecord]:
        """Return current stock levels for a part."""

    @abstractmethod
    def get_open_purchase_orders(self, part_id: str) -> list[PurchaseOrder]:
        """Return all open POs for a part."""

    @abstractmethod
    def get_supplier_info(self, part_id: str) -> dict:
        """Return preferred supplier details for a part."""

    @abstractmethod
    def connector_name(self) -> str:
        """Human-readable connector identifier."""

    @abstractmethod
    def is_live(self) -> bool:
        """True if connecting to a real system."""


class QualityConnector(ABC):
    """Abstract Quality system connector interface."""

    @abstractmethod
    def get_open_tickets(self, product: Optional[str] = None, region: Optional[str] = None) -> list[QualityTicket]:
        """Return open quality tickets, optionally filtered by product/region."""

    @abstractmethod
    def get_ticket(self, ticket_id: str) -> Optional[QualityTicket]:
        """Return a single ticket by ID."""

    @abstractmethod
    def create_ticket(
        self,
        title: str,
        description: str,
        product: str,
        region: str,
        priority: str = "Medium",
        assignee: str = "Product Care Team",
    ) -> QualityTicket:
        """Create a new quality ticket and return it."""

    @abstractmethod
    def update_ticket_status(self, ticket_id: str, status: str) -> bool:
        """Update the status of an existing ticket. Returns True on success."""

    @abstractmethod
    def connector_name(self) -> str:
        """Human-readable connector identifier."""

    @abstractmethod
    def is_live(self) -> bool:
        """True if connecting to a real system."""
