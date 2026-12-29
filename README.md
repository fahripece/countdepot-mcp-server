# countdepot-mcp-server

MCP style AI tools for CountDepot inventory with tenant scoping and audit logs.

This project exposes CountDepot inventory operations as Model Context Protocol (MCP) style tools, so AI assistants can safely query and act on inventory data within strict tenant boundaries.

## Why

AI tools are only useful in production if they respect the same boundaries as the application itself: tenant isolation, least-privilege access, and an audit trail for every action. This server demonstrates that pattern for CountDepot, a multi-tenant inventory and checkout platform for nonprofits.

## Tools

- `search_inventory` — search inventory items within a tenant
- `get_inventory_item` — fetch a single item by SKU within a tenant
- `check_availability` — check available quantity for an item
- `reserve_inventory` — create a reservation, recorded in the audit log
- `get_audit_log` — read recent audit entries for a tenant

Every tool requires an explicit `tenant_id`. Requests without a tenant, or for items outside the tenant, are rejected and audited.

## Design principles

- **Tenant scoping first:** no tool can read or modify another tenant's data.
- **Audit everything:** each tool call appends an audit entry with tenant, tool, outcome, and timestamp.
- **Small, typed surface:** tools take explicit arguments and return structured results.
- **Testable without external services:** the core logic in `server.py` runs against an in-memory store, so tests need no credentials or network.

## Run the tests

```bash
python -m pytest tests/test_server.py
```

## What this demonstrates

- Designing AI tool interfaces for a real multi-tenant product
- Applying tenant isolation and audit logging to AI-driven actions
- Building testable, dependency-light Python services

## Security note

This repository contains no credentials, secrets, or client details. Sample data is illustrative only.
