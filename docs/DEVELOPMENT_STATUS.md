# BLACX POS — Development Status

> This file is a hand-maintained project checkpoint. Update it after verified work. Do not mark a feature complete merely because code was generated.

## Current project baseline

- Project approval: **Approved to proceed** by the project owners on 2026-12-14.
- Requirements document: `BLACKX SOFTWARE REQUIREMENTS SPECIFICATION.docx`
- SRS version/status: 1.0 / Requirements Draft
- SRS target first release: January 2027
- Initial terminal: one active bartender terminal
- Required deployment model: hybrid local/cloud
- Approved for Phase 1: Python/Django, PostgreSQL, modular Django apps and template/static foundation. Bootstrap/HTMX, PWA and local/cloud deployment details remain proposals or open decisions.
- Additional approved requirements: maintenance, recurring and miscellaneous expenses and their inclusion in financial reports; details are recorded in `DECISION_LOG.md` and `architecture/TECHNICAL_DESIGN.md`.
- PostgreSQL provisioning: the project owner reports that `blacx_pos` is now migrated into the dedicated `blacx_pos` schema; `blacx_pos_migration` owns the 11 existing tables and 10 sequences, and `blacx_pos_app` has restricted runtime privileges. Existing migration history is preserved. These database facts are owner-reported; this task did not apply schema changes or grants.

## Implementation status

Use only these statuses: `Not started`, `In progress`, `Implemented`, `Tested`, `Accepted`, `Blocked`.

| Module / capability | Status | Notes / evidence |
|---|---|---|
| Project implementation | In progress | Official project authorization and Phase 1 foundation decisions recorded 2026-12-14. |
| Repository and Django foundation | Tested | The project owner reports that development PostgreSQL uses `blacx_pos` and the dedicated application schema with restricted `blacx_pos_app` access; existing migrations and history are preserved. |
| Authentication and permissions | In progress | Custom account, login/logout, password change, idle session expiry, lockout, audit events, group permissions and tested one-time bootstrap command. Existing migrations are preserved in the dedicated application schema per the project owner's latest report. |
| Employee management | In progress | Employee create/update/deactivation, actor timestamps and permission-controlled system access roles pass isolated tests. Existing migrations are preserved in the dedicated application schema per the project owner's latest report. |
| PostgreSQL application schema | Tested | Owner-reported roles, ownership and schema isolation remain the baseline. The current task states that accounts/catalog/employees/inventory migrations and the inventory grants workflow are complete; this development task did not connect to `blacx_pos` to reverify them. |
| Initial Owner account | Blocked | The latest database verification did not state whether the initial Owner bootstrap has been completed. Verify the current state before any bootstrap attempt; never run it twice. |
| Shifts and attendance | Not started | Flexible shifts; audited corrections |
| Product catalogue and pricing | Tested | Catalogue foundation and corrective fixes pass 14 focused catalogue tests and the current full unit suite. The current task states both catalog migrations are applied; no Product-to-StockItem relationship or business catalogue data is inferred. Owner decisions remain separate blockers. |
| Orders and customer bills | Not started | Open bills, changes and history |
| Payments | Not started | Cash, manual M-Pesa, mixed payment and duplicate reference prevention |
| Cash handovers and reconciliation | Not started | Handover is internal transfer |
| Basic inventory deduction | Not started | Initial release requirement |
| Inventory foundation and stock movement | Tested | The task-provided current state reports inventory migrations and grants complete; this task did not query the live DB. 23 focused PostgreSQL inventory tests pass; the 57-test SQLite suite passes with 2 PostgreSQL-only skips. Stock items can be assigned to an existing location, and stock-item creation/audit atomicity is failure-tested. Product mapping remains an owner decision; see `operations/PHASE3_INVENTORY_PRODUCTION_READINESS_AUDIT.md`. |
| Receipts and printing | Not started | Printer model still open |
| Basic sales reports | Not started | Initial release requirement |
| Audit trail | Not started | Required for significant actions |
| Offline local operation | Not started | Must be verified without internet |
| Cloud synchronisation | Not started | Architecture and conflict rules must be designed and tested |
| Keg management | Not started | Later Phase 3 module |
| Suppliers and deliveries | Not started | Later Phase 3 modules |
| Stock counts and adjustments | Not started | Later Phase 3 module |
| Wastage and returns | Not started | Later Phase 3 module |
| Expenses and supplier payments | Not started | Later phase |
| Financial reports / WAC / P&L | Not started | Later phase |
| Management dashboard and notifications | Not started | Later phase |
| External integrations | Not started | M-Pesa API and eTIMS deferred |

## Current task

- **2026-12-17 inventory foundation checkpoint:** Added failure-injection coverage proving stock-item creation rolls back if its audit event fails. Corrected the inventory plan's stale statement that catalogue models do not exist and documented the item/audit atomicity invariant. SQLite full suite: 57 run, 55 passed and 2 PostgreSQL-only tests skipped. Isolated PostgreSQL inventory suite: 23/23 passed. Django system check clean; `makemigrations --check --dry-run` reports no changes. No migrations, grants or live database operations were performed.
- **2026-12-17 existing-location assignment:** Removed the hard-coded `bar` assignment from stock item creation; the form now requires a currently configured location. This creates no locations and no catalogue mappings. SQLite full suite: 56 run, 54 passed and 2 PostgreSQL-only tests skipped. PostgreSQL inventory suite: 22/22 passed. `makemigrations --check --dry-run` reports no changes. No live database, migration or grant operation was performed in this task. The task-provided migration/grant status was accepted as context and not independently rechecked.
- **Files:** `backend/apps/inventory/forms.py`, `backend/apps/inventory/views.py`, `tests/unit/test_inventory.py`, `operations/PHASE3_INVENTORY_PLAN.md`, `operations/PHASE3_CATALOGUE_INVENTORY_OWNER_DECISIONS.md`, `operations/PHASE3_CATALOGUE_OWNER_DECISION_GAPS.md`, `operations/PHASE3_INVENTORY_PRODUCTION_READINESS_AUDIT.md` and this status file. No migration file changed.
- **Remaining blocker:** Product identity, StockItem relationship/cardinality, canonical unit/precision, historical mapping and deduction timing still need explicit owner decisions before catalogue-inventory integration.
- **2026-12-17 inventory foundation hardening:** Updated opening replay matching and added source-ID conflict, atomic failure, DB constraint, permission, UI replay, concurrency, migration, sequence and runtime privilege tests. Audit/DBA proposal updated. Focused PostgreSQL inventory suite: 20/20 passed; complete SQLite suite: 54 tests, 52 passed and 2 PostgreSQL-only skipped; no model/migration drift. No migration or grant executed. The PostgreSQL test settings use `blacx_pos_test_runner`; a read-only setup diagnostic also queried catalog metadata from its maintenance database `postgres`, as disclosed in the audit. No live `blacx_pos` application database was contacted. |

- **Task:** Corrected, read-only Catalogue production DBA preflight package.
- **Date:** 2026-12-16.
- **Modules/files:** Added/fixed the `catalog` Django app permission signal, inactive-category-aware Product form, transaction-safe effective-dated price creation, effective-date uniqueness constraint, audit events, templates and focused tests. Added `catalog.0001_initial` and `catalog.0002_sellingpricehistory_catalog_price_option_effective_uniq`. Preserved existing inventory models and migrations.
- **Dependencies:** No new dependencies.
- **Migrations:** Reviewed `catalog.0001_initial` and additive `catalog.0002_sellingpricehistory_catalog_price_option_effective_uniq`. Both are additive and do not modify existing account, employee or inventory records. `catalog.0001_initial` depends only on accounts via `settings.AUTH_USER_MODEL`; `0002` depends on `catalog.0001_initial` and the swappable account user. Neither has a test-database dependency. No live migration was executed.
- **DBA preflight package:** Added `operations/PHASE3_CATALOGUE_PREFLIGHT_CURRENT.sql` for current-state role/database/schema checks, actual object ownership and runtime privileges, migration-role defaults, preserved account/audit permissions, expected future catalogue/inventory object absence, app ownership counts and an Owner-account baseline. Added `operations/PHASE3_CATALOGUE_POST_MIGRATION_VERIFY.sql` for the four catalogue tables and sequences, runtime least-privilege checks, audit/account/inventory preservation, Owner-count comparison and Django migration records. The prior combined `PHASE3_CATALOGUE_PRODUCTION_DBPREFLIGHT.sql` is marked superseded because it could call privilege functions for absent catalogue objects.
- **Tests/checks:** The 14-test catalogue suite and 42-test complete unit suite pass on isolated in-memory SQLite settings. A dedicated PostgreSQL `blacx_pos_test_runner` run was reported successful with 42/42 tests; it preserved the test database using `--keepdb`, and catalogue plus inventory migrations were applied only in that isolated test database. Django system checks pass and `makemigrations --check --dry-run` reports no model-state drift. `showmigrations catalog inventory` confirms all catalogue and inventory migrations remain unapplied in the live migration state checked locally.
- **Database safety:** The project owner reports the development schema, roles, ownership and existing migrations are correctly provisioned. The latest task states catalogue and inventory migrations remain unapplied in the live database. The catalogue and inventory grant proposals are separate and unapplied. No database or role was modified.
- **Corrective fixes:** The post-migrate signal now grants only add/change/view catalogue permissions to Owner/Manager and view-only permissions to Bartender/Waiter. `ProductForm` retains an existing inactive current category while excluding inactive categories for new Products. Price creation locks the ProductSellingOption, calculates `previous_unit_price` in the same transaction and handles duplicate effective-time `IntegrityError` safely. `SellingPriceHistory` now has a database unique constraint on `(selling_option, effective_at)`. Broad constraint assertions were replaced with exact `IntegrityError` assertions.
- **PostgreSQL readiness:** **NOT READY for live production migration.** The isolated PostgreSQL test was successful, but live role/schema/table/sequence ownership and runtime privileges have not been reverified by an authorized DBA. Both new SQL scripts are read-only and have not been executed. Production migration remains unauthorized; DBA query results and a dated preflight report are outstanding. The catalogue migration can be independently planned because it has no inventory dependency. Migration execution must use the authorized `blacx_pos_migration` connection only after explicit authorization.
- **Known open points:** Product identity/SKU granularity, stock units and precision, serving quantities/prices, composite products, deactivation behavior and existing StockItem mapping remain owner decisions. Catalogue intentionally has no Product-to-StockItem foreign key. Sale/consumption deduction timing remains a TDD proposal, and the Decision Log leaves WAC/COGS treatment open.
- **Owner bootstrap:** Its current completion status was not included in the latest database verification; verify before any attempt.
- **Next action:** An authorized DBA reviews the new scripts, confirms the connection targets only `blacx_pos`, executes only `operations/PHASE3_CATALOGUE_PREFLIGHT_CURRENT.sql`, saves actual results in a dated report and resolves unexpected ownership or privilege findings. The post-migration script must be run only after separate explicit production migration authorization and successful catalogue migrations. No script has been executed by this task; DBA results are outstanding. Supplier, delivery, sales and Product–StockItem work remain deferred.
- **Branch:** `main`.
- **Last verified commit:** `c7b3e96` (initial project commit; current implementation remains uncommitted).
- **Known open decisions:** Hardware, hosting and detailed sync architecture decisions remain open.

## Implementation roadmap

1. **Foundation and identity:** Phase 1 and Phase 2 authentication/employee work are reported implemented; confirm Owner bootstrap status before operational use.
2. **Core POS:** Catalogue and prices, sales/orders, bills, payments, cash management and receipts remain separate work.
3. **Phase 3 inventory controls:** Follow the incremental sequence and acceptance criteria in `operations/PHASE3_INVENTORY_PLAN.md`. Inventory migrations/grants are reported applied; defer Product–StockItem integration until owner decisions and an explicit historical data map are approved.
4. **Later management:** Expenses and supplier payments, advanced financial reports, management dashboards and notifications remain out of this Phase 3 task.
5. **Cloud synchronization and production readiness:** Implement approved sync/conflict policies, backup/recovery, deployment and deferred integrations only after the required decisions are approved.

Phase 3 is authorized. This checkpoint stops after the inventory foundation; report its results before beginning the next module.

## Update this file after each substantial task

Record:
- Date and task completed.
- Modules and files created/modified.
- Database migrations added and whether applied.
- Tests run and exact pass/fail result.
- Manual verification performed.
- Bugs, limitations and security concerns.
- Follow-up work and blockers.

Do not state that tests passed unless they were actually run. Do not claim a module is accepted without project-owner acceptance.
