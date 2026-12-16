# BLACX POS

The BLACX POS Phase 1 Django foundation is in place. It includes environment-based
development/production settings, a PostgreSQL-backed health check, and foundation tests.
Business workflows, business models and migrations have not been implemented.

## Foundation stack
- Python + Django backend
- PostgreSQL connection configuration
- Django template and static-file configuration

## Important architecture note
Do not implement offline support by copying databases in both directions.
Use durable local transactions, an outbox/change journal, idempotent sync operations,
conflict rules, and monitoring. Define the final local/cloud topology before production.

The database health check returns HTTP 503 when its database query fails. PostgreSQL
connectivity is not considered verified until a real PostgreSQL connection succeeds.

## Development setup

See `docs/operations/DEVELOPMENT_WORKFLOW.md` for Windows setup, environment variables,
database verification, server and test commands.

## Main areas
- `backend/apps/`: independently maintained business modules
- `frontend/`: templates, static assets and PWA files
- `local_runtime/`: local installation and offline runtime configuration
- `deployment/`: container, service and installation assets
- `docs/`: architecture, setup, operating and recovery documentation
- `tests/`: unit, integration and acceptance tests

## Planned implementation order
1. `core`, `accounts`, `employees`, `shifts`, `attendance`
2. `catalog`, `sales`, `payments`, `cash_management`, `receipts`
3. `inventory`, `audit`, `approvals`, `reports`
4. `sync`, `notifications`, supplier/expense modules and integrations

Confirm the existing touchscreen computer, hosting approach, printer model, and final
local/cloud architecture before selecting deployment-specific settings.
