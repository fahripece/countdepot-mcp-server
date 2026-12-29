"""MCP style AI tools for CountDepot inventory.

Every tool is tenant-scoped: callers must pass an explicit tenant_id,
and no tool can read or modify another tenant's data. Each call is
recorded in an audit log. The in-memory store keeps the core logic
testable without credentials, network access, or external services.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


class TenantScopeError(PermissionError):
    """Raised when a request is missing a tenant or crosses tenants."""


@dataclass
class InventoryItem:
    tenant_id: str
    sku: str
    name: str
    quantity: int
    reserved: int = 0

    @property
    def available(self) -> int:
        return max(self.quantity - self.reserved, 0)

    def as_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "sku": self.sku,
            "name": self.name,
            "quantity": self.quantity,
            "reserved": self.reserved,
            "available": self.available,
        }


@dataclass
class CountDepotMCPServer:
    """Tenant-scoped inventory tools with audit logging."""

    items: dict[tuple[str, str], InventoryItem] = field(default_factory=dict)
    audit_log: list[dict[str, Any]] = field(default_factory=list)

    def _require_tenant(self, tenant_id: str | None) -> str:
        if not tenant_id:
            raise TenantScopeError("tenant_id is required")
        return tenant_id

    def _audit(self, tenant_id: str | None, tool: str, outcome: str, detail: str = "") -> None:
        self.audit_log.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "tenant_id": tenant_id,
                "tool": tool,
                "outcome": outcome,
                "detail": detail,
            }
        )

    def _get(self, tenant_id: str, sku: str) -> InventoryItem:
        item = self.items.get((tenant_id, sku))
        if item is None:
            raise TenantScopeError(f"item {sku!r} not found for tenant {tenant_id!r}")
        return item

    def add_item(self, tenant_id: str, sku: str, name: str, quantity: int) -> dict[str, Any]:
        tenant_id = self._require_tenant(tenant_id)
        item = InventoryItem(tenant_id=tenant_id, sku=sku, name=name, quantity=quantity)
        self.items[(tenant_id, sku)] = item
        self._audit(tenant_id, "add_item", "ok", sku)
        return item.as_dict()

    def search_inventory(self, tenant_id: str, query: str = "") -> list[dict[str, Any]]:
        tenant_id = self._require_tenant(tenant_id)
        q = query.lower()
        results = [
            item.as_dict()
            for (tid, _sku), item in sorted(self.items.items())
            if tid == tenant_id and (q in item.name.lower() or q in item.sku.lower())
        ]
        self._audit(tenant_id, "search_inventory", "ok", query)
        return results

    def get_inventory_item(self, tenant_id: str, sku: str) -> dict[str, Any]:
        tenant_id = self._require_tenant(tenant_id)
        try:
            item = self._get(tenant_id, sku)
        except TenantScopeError:
            self._audit(tenant_id, "get_inventory_item", "denied", sku)
            raise
        self._audit(tenant_id, "get_inventory_item", "ok", sku)
        return item.as_dict()

    def check_availability(self, tenant_id: str, sku: str) -> dict[str, Any]:
        item = self.get_inventory_item(tenant_id, sku)
        return {"sku": sku, "available": item["available"], "in_stock": item["available"] > 0}

    def reserve_inventory(self, tenant_id: str, sku: str, quantity: int) -> dict[str, Any]:
        tenant_id = self._require_tenant(tenant_id)
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        try:
            item = self._get(tenant_id, sku)
        except TenantScopeError:
            self._audit(tenant_id, "reserve_inventory", "denied", sku)
            raise
        if quantity > item.available:
            self._audit(tenant_id, "reserve_inventory", "denied", f"{sku}: insufficient stock")
            raise ValueError("insufficient available inventory")
        item.reserved += quantity
        self._audit(tenant_id, "reserve_inventory", "ok", f"{sku} x{quantity}")
        return item.as_dict()

    def get_audit_log(self, tenant_id: str, limit: int = 50) -> list[dict[str, Any]]:
        tenant_id = self._require_tenant(tenant_id)
        entries = [e for e in self.audit_log if e["tenant_id"] == tenant_id]
        return entries[-limit:]

    def list_tools(self) -> list[str]:
        return [
            "search_inventory",
            "get_inventory_item",
            "check_availability",
            "reserve_inventory",
            "get_audit_log",
        ]


def create_demo_server() -> CountDepotMCPServer:
    """Illustrative sample data only; no real client details."""
    server = CountDepotMCPServer()
    server.add_item("demo-tenant", "SKU-001", "Folding chairs", 120)
    server.add_item("demo-tenant", "SKU-002", "Projector", 8)
    return server


if __name__ == "__main__":
    demo = create_demo_server()
    print("Tools:", ", ".join(demo.list_tools()))
    print(demo.search_inventory("demo-tenant"))
