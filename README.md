# BLACX POS — Project Structure

This is a proposed Django-based project scaffold for the BLACX POS system.
It creates the folder layout only; it does not contain application logic,
database migrations, credentials, or production configuration.

## Proposed stack
- Python + Django for backend and business rules
- PostgreSQL for persistent data
- Django templates + Bootstrap + HTMX for the touchscreen and management UI
- PWA capabilities for an installable browser-based POS interface
- A local-first runtime with a controlled, auditable sync service to cloud services

## Important architecture note
Do not implement offline support by copying databases in both directions.
Use durable local transactions, an outbox/change journal, idempotent sync operations,
conflict rules, and monitoring. Define the final local/cloud topology before production.

## Main areas
- `backend/apps/`: independently maintained business modules
- `frontend/`: templates, static assets and PWA files
- `local_runtime/`: local installation and offline runtime configuration
- `deployment/`: container, service and installation assets
- `docs/`: architecture, setup, operating and recovery documentation
- `tests/`: unit, integration and acceptance tests

## Suggested first implementation order
1. `core`, `accounts`, `employees`, `shifts`, `attendance`
2. `catalog`, `sales`, `payments`, `cash_management`, `receipts`
3. `inventory`, `audit`, `approvals`, `reports`
4. `sync`, `notifications`, supplier/expense modules and integrations

Confirm the existing touchscreen computer, hosting approach, printer model, and final
local/cloud architecture before selecting deployment-specific settings.
