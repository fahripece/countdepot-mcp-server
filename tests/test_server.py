"""Tests for tenant scoping and audit logging in server.py."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from server import CountDepotMCPServer, TenantScopeError


@pytest.fixture()
def server():
    s = CountDepotMCPServer()
    s.add_item("tenant-a", "SKU-001", "Folding chairs", 120)
    s.add_item("tenant-a", "SKU-002", "Projector", 8)
    s.add_item("tenant-b", "SKU-001", "Folding chairs", 40)
    return s


def test_search_is_tenant_scoped(server):
    results = server.search_inventory("tenant-a", "chairs")
    assert [r["sku"] for r in results] == ["SKU-001"]
    assert results[0]["quantity"] == 120


def test_other_tenant_cannot_read_item(server):
    with pytest.raises(TenantScopeError):
        server.get_inventory_item("tenant-b", "SKU-002")


def test_tenant_id_is_required(server):
    with pytest.raises(TenantScopeError):
        server.search_inventory("")


def test_check_availability(server):
    assert server.check_availability("tenant-a", "SKU-002") == {
        "sku": "SKU-002",
        "available": 8,
        "in_stock": True,
    }


def test_reserve_reduces_availability(server):
    item = server.reserve_inventory("tenant-a", "SKU-002", 3)
    assert item["reserved"] == 3
    assert item["available"] == 5


def test_reserve_more_than_available_fails(server):
    with pytest.raises(ValueError):
        server.reserve_inventory("tenant-a", "SKU-002", 99)


def test_audit_log_records_calls_per_tenant(server):
    server.search_inventory("tenant-a", "chairs")
    server.reserve_inventory("tenant-a", "SKU-001", 10)
    log = server.get_audit_log("tenant-a")
    tools = [entry["tool"] for entry in log]
    assert "search_inventory" in tools
    assert "reserve_inventory" in tools
    assert all(entry["tenant_id"] == "tenant-a" for entry in log)


def test_denied_access_is_audited(server):
    with pytest.raises(TenantScopeError):
        server.get_inventory_item("tenant-b", "SKU-002")
    log = server.get_audit_log("tenant-b")
    assert any(entry["outcome"] == "denied" for entry in log)
