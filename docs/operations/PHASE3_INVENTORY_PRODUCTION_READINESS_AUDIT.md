# Phase 3 Inventory Foundation Production-Readiness Audit

**Audit date:** 2026-12-17  
**Scope:** `inventory.0001_initial`, `inventory.0002_stockmovement_inventory_stockmovement_one_opening_per_item`, inventory models/services/views/forms/signals/tests and migration/role dependencies.  
**Database safety:** No connection or operation was made against the live `blacx_pos` application database. The PostgreSQL test suite used the configured test runner and `blacx_pos_test_runner` test database. During troubleshooting, one read-only diagnostic query connected as `blacx_pos_test_runner` to its configured maintenance database, `postgres`, to inspect catalog metadata; it performed no writes. No Pochi Langu database or configuration was accessed.

## Later current-state note

A later task reports that both inventory migrations and the database grants workflow are complete, that the Bar location exists, and that no stock items or movements have been created. This audit's original “NOT READY for production migration” finding predates that report; the live database was not independently queried in this follow-up. The remaining Product-to-StockItem mapping, unit/identity and stock deduction decisions are still unresolved.

## Executive finding

**Application and isolated-test fixes: implemented. Live production migration: NOT READY.**

Opening-stock retries now use source ID plus business payload, the transaction/authorization/constraint cases are covered, and the PostgreSQL row-lock race and runtime privilege envelope pass in the isolated test database. No migration or database operation is required for these code changes. Production migration remains blocked on current DBA evidence and unresolved owner decisions; this task did not inspect the live database.

## Finding summary

| Area | Status | Result |
|---|---|---|
| Migration scope and dependency graph | PASS | Both migrations are additive and inventory 0001 depends on the swappable accounts user; 0002 depends on inventory 0001. |
| Existing catalogue/accounts migration compatibility | PASS | Inventory does not depend on catalogue. The migration graph allows accounts 0001/0002, employees 0001 and catalogue migrations to coexist. |
| Decimal and uniqueness constraints | PASS | Quantity/cost values use `DecimalField`; opening uniqueness and source-ID uniqueness are present. |
| Opening-stock transaction and retry | PASS | Movement and audit event are created in one transaction; matching source-ID retries return the existing movement. |
| Opening-stock permissions | PASS | Owner/Manager receive permissions through the post-migrate signal; views and service require the custom permission. |
| Append-only runtime protection | PASS with boundary | PostgreSQL tests verify `blacx_pos_app` is not owner and lacks effective UPDATE/DELETE/TRUNCATE on stock movements and account audit events in the isolated test DB. The grant proposal supplies only required SELECT/INSERT rights. Production privilege state is still unverified. |
| Live role/schema isolation | NEEDS DECISION | The repository records expected separation, but no authorized current-state DBA output is in this audit. |
| Stock-to-catalogue mapping | NEEDS DECISION | Existing `StockItem` is not linked to `catalog` and owner decisions INV-01/INV-02/CAT-01 through CAT-05 remain open. |
| Stock movement sign and available-stock rules | NEEDS DECISION | The foundation has no delivery/sale/return/etc. workflow. Movement signing and negative-stock policy must be owner-approved before those workflows are enabled. |
| Test evidence | PASS | 19 inventory tests pass on isolated PostgreSQL; 17 pass and 2 PostgreSQL-only tests are skipped on isolated SQLite. |

## Migration review

### `inventory.0001_initial`

- PASS: creates `StockLocation`, `StockItem` and `StockMovement`.
- PASS: seeds exactly `code=bar`, `name=Bar` using `get_or_create`; rollback is a noop.
- PASS: protects created stock items/movements from FK deletion through `PROTECT`.
- PASS: opening stock requires positive quantity, non-null cost, verifier and verification time in a database check.
- PASS: source ID is globally unique and movement quantity/cost/reason/source constraints are in the database.
- PASS: no existing table drop, field removal or data rewrite is present.
- RISK: migration 0001 creates the Bar location before production stock-mapping decisions; do not add any implied catalogue mapping or historical stock row.
- RISK: `CheckConstraint(condition=~Q(quantity_delta=0))` permits arbitrary sign for future movement types. This is not a defect in the foundation but is insufficient for later movement services.

### `inventory.0002_stockmovement_inventory_stockmovement_one_opening_per_item`

- PASS: adds the conditional unique constraint for one opening movement per StockItem.
- PASS: no data migration or destructive operation.
- PASS: separate migration preserves migration history and allows rollback by Django to migration 0001.
- PASS: the PostgreSQL concurrency test confirms row locking makes simultaneous same-item matching source-ID replays return the same movement with one committed opening row and audit event.

### Dependency verification

The inventory migrations depend on `accounts.User` through the swappable dependency and therefore resolve after the accounts migration chain. They do not depend on catalogue migrations. This is appropriate for the foundation because no Product/StockItem relationship is implemented.

The migration graph in isolated SQLite is:

- `accounts.0001_initial`
- `accounts.0002_user_must_change_password`
- `catalog.0001_initial`
- `catalog.0002_sellingpricehistory_catalog_price_option_effective_uniq`
- `employees.0001_initial`
- `inventory.0001_initial`
- `inventory.0002_stockmovement_inventory_stockmovement_one_opening_per_item`

`makemigrations --check --dry-run` reports no model-state drift.

## Required code/test fixes — disposition

1. **Resolved — append-only runtime privilege boundary:** No trigger is required for the application role under the approved role-separation design. PostgreSQL effective privilege checks must show `blacx_pos_app` is not table/schema owner and has no effective UPDATE, DELETE or TRUNCATE rights on `StockMovement` or `AccountAuditEvent`, including inherited rights. The runtime role may have only the SELECT/INSERT rights needed by application code. Migration/schema owners and superusers remain trusted and can alter/drop objects or disable triggers; Python model guards are not a database security boundary. A trigger would be optional defense-in-depth, not a substitute for least privilege, and adds owner-bypass/maintenance complexity.
2. **Resolved — stable idempotency:** `_matches_opening` now compares the existing source's stock item, opening type, quantity, unit cost and normalized reason; authorization is checked before any replay. A different authorized manager receives the original row with original actor/verifier unchanged.
3. **Resolved — reconciliation:** tests cover replay with a different item, movement type, quantity, cost or reason.
4. **Resolved — concurrency:** PostgreSQL `TransactionTestCase` runs simultaneous matching requests and verifies one movement, one audit event and identical returned movement IDs.
5. **Resolved — atomicity:** injected audit failure rolls back the movement; injected movement failure does not write an audit event.
6. **Resolved — database checks:** bulk insert tests bypass model save and verify constraints reject missing verifier, verification time, opening cost, zero quantity and unknown movement type.
7. **Resolved — permissions:** tests cover Owner/Manager/Bartender/Waiter, anonymous UI access, direct service authorization and replay authorization.
8. **Resolved — PostgreSQL checks:** isolated PostgreSQL tests verify applied inventory migrations, expected constraints, both BigAuto sequences, test-runner sequence access, and absence of runtime owner/update/delete/truncate rights. The test intentionally does not apply or validate the production grants proposal.
9. **Preserved decision:** no product-to-stock mapping or migration was added.

## Security and integrity findings

- PASS: manager-only service permission is checked before opening stock.
- PASS: stock item creation and opening movement are actor-attributed.
- PASS: opening movements and audit events are committed atomically.
- PASS: stock item and movement deletion are protected from accidental FK deletion.
- PASS with boundary: the isolated PostgreSQL privilege test confirms the runtime role cannot update/delete/truncate ledger or audit tables and is not their owner. The production database requires the same DBA verification before release.
- Limitation: model-level immutability is bypassable by bulk ORM/database access. The security boundary is PostgreSQL effective privileges for the runtime identity, not Django's `save()`/`delete()` guards.
- Limitation: migration/schema owners and superusers remain trusted. No trigger was added because insert-only runtime privileges meet the defined application-role protection; a trigger cannot constrain a superuser or trusted owner who can disable it.
- RISK: `AccountAuditEvent.save()` uses `self.pk` as immutability detection. Django-created audit events receive a normal BigAuto primary key after insert. Bulk update/delete bypass it.
- RISK: no negative-stock constraint or business sign validation exists. This is acceptable for a foundation only and must remain incomplete until approved movement workflows exist.
- RISK: opening stock is represented as a self-verified manager movement (`actor=manager`, `verified_by=manager`). Whether separate requester/verifier approval is required remains open.
- PASS: a form-level replay test posts the same hidden source ID twice and confirms one movement and one audit event.

## Migration execution plan

Do not execute this plan without explicit project-owner authorization and dated DBA approval.

1. DBA confirms database `blacx_pos`, never Pochi Langu or another database.
2. DBA confirms the exact roles `blacx_pos_app`, `blacx_pos_migration` and `blacx_pos_test_runner` and attributes; all remain separate.
3. DBA confirms `blacx_pos_migration` owns the schema, existing objects and future inventory objects; `blacx_pos_app` has no schema `CREATE`, database `CREATE`, table ownership or broad DML.
4. DBA executes the read-only current-state inventory preflight and records actual output.
5. Stop application traffic or use an approved maintenance window.
6. Take and verify a backup/restoration sample for the migration window.
7. Run `python backend\manage.py migrate inventory 0002 --settings=config.settings.migration --plan` for review only; do not add `--fake`.
8. After authorization, migrate using only `blacx_pos_migration` and `config.settings.migration`:
   `python backend\manage.py migrate inventory --settings=config.settings.migration --noinput`
9. Apply the separate least-privilege grant proposal, or reject it if any result differs from the proposal.
10. Run the inventory post-migration verification script.
11. Run `showmigrations inventory` and verify exactly 0001/0002 applied.
12. Run isolated inventory tests against PostgreSQL with `blacx_pos_test_runner`; do not run tests against `blacx_pos`.
13. Compare row counts and key migration/account records before and after. Inventory migrations may add the Bar location only; no stock or movement rows should be created.

## Rollback plan

- Preferred rollback: restore application code and stop the inventory release; do not reverse the migration if new StockItem or StockMovement rows may exist.
- Django reversible rollback is available to `inventory.0001_initial`; it would remove the opening constraint, movement/item/location tables and the Bar seed.
- Do not reverse inventory migrations while production inventory/audit data exist unless an authorized DBA has assessed and approved exact data consequences.
- Backup restore is the only fallback for unanticipated live data loss; record migration command, timestamp, role, database, backup identifier and verification evidence.

## Rollback and verification checklist

- [ ] Backup completed and restore path tested.
- [ ] Database name is `blacx_pos`.
- [ ] Migration role is `blacx_pos_migration`.
- [ ] Application role is `blacx_pos_app`.
- [ ] Test runner is `blacx_pos_test_runner`.
- [ ] No Pochi Langu role, schema, credential or configuration reference appears in the execution.
- [ ] Both migrations appear once in `django_migrations`.
- [ ] Stock-location seed exists once as `bar`.
- [ ] StockItem/StockMovement table and sequence owners are `blacx_pos_migration`.
- [ ] Runtime app role has USAGE on the schema.
- [ ] Runtime app role has only reviewed inventory SELECT/INSERT privileges.
- [ ] Runtime app role has no inventory UPDATE/DELETE/TRUNCATE, schema CREATE or database CREATE privilege.
- [ ] Runtime app role has no audit UPDATE/DELETE/TRUNCATE privilege.
- [ ] Existing account, employee, migration and audit row counts/critical identifiers are unchanged.
- [ ] No unexpected StockItem or StockMovement rows were created by migration.
- [ ] `inventory.0001_initial` and `inventory.0002_stockmovement_inventory_stockmovement_one_opening_per_item` are applied without model drift.
- [ ] Rollback decision documented before beginning; no rollback is run while application writes are occurring.

## Implementation and verification follow-up — 2026-12-17

- Updated `record_initial_stock` replay matching to exclude actor/verifier identity while rechecking the caller's manager permission. Original movement actor and verifier remain unchanged.
- Added source-ID conflict, transaction failure injection, database constraint, role/UI/service permission, PostgreSQL migration/sequence/privilege and concurrent replay tests.
- No migration files changed; model state is unchanged.
- SQLite focused inventory: **20 run, 18 passed, 2 skipped** (PostgreSQL-only tests), OK.
- SQLite complete unit suite: **54 run, 52 passed, 2 skipped**, OK.
- PostgreSQL focused inventory: **20 run, 20 passed**, OK using `--keepdb`. Configured target database/user: `blacx_pos_test_runner`; this differs from `blacx_pos`, `blacx_pos_app` and `blacx_pos_migration`.
- No migrations or grants were executed. The PostgreSQL suite uses Django's configured maintenance database for test-database management; the one explicit diagnostic connection to `postgres` was read-only as stated above. No production application database was contacted.
- The concurrency test uses serialized rollback; setup restores only the test fixture Bar location if missing from the preserved isolated test database.
- Production readiness remains conditional on DBA confirmation of actual ownership, role membership, effective grants, schema search paths and migration records, plus owner decisions listed below.

## Unresolved production decisions

- Product, stock-item, package and unit relationship.
- Catalogue identity/cardinality and base-unit precision.
- Product-to-StockItem mapping for existing rows.
- Which employee/role may open, count or separately verify stock.
- Reservation/deduction timing and negative-stock policy.
- Two-person versus single-manager verification.
- WAC/COGS treatment for sales, returns, wastage and complimentary movements.
- Whether additional database trigger defense-in-depth is desired beyond the runtime role's verified least-privilege boundary.
- Backup RPO/RTO and migration maintenance window.

## Inventory foundation checkpoint — 2026-12-17

- Reviewed stock-item creation/location selection, movement and opening-stock
  protections, authorization, audit behavior, PostgreSQL privilege tests and the
  inventory decision register.
- Added failure-injection coverage proving stock-item creation and its audit event
  roll back together when audit insertion fails. The view already performs both
  writes inside one transaction; this adds regression evidence without changing
  application behavior.
- Corrected `PHASE3_INVENTORY_PLAN.md`: catalogue models exist, but Product-to-StockItem
  integration does not. Added stock-item/audit atomicity to the foundation acceptance
  criteria.
- SQLite full unit suite: **57 run, 55 passed, 2 PostgreSQL-only skipped**, OK.
- Isolated PostgreSQL inventory suite: **23/23 passed**, OK using
  `blacx_pos_test_runner`. This run includes the migration, sequence and runtime
  privilege verification test.
- `manage.py check`: **no issues**. `makemigrations --check --dry-run`: **no changes
  detected**.
- No migration files, grants or live database state were changed or checked. The
  migration/grants status remains task-reported; no production database was contacted.
- Phase 3 remains incomplete. Product/StockItem identity, units, mapping, deduction
  timing, stock valuation and future workflow decisions remain open; the Phase 2
  acceptance dependency remains unresolved.
