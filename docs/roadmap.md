# BLACX POS Development Roadmap and Status

- **Audit date:** 2026-12-17
- **Purpose:** Evidence-based roadmap status for development coordination.
- **Scope:** Documentation and repository review only. No code or database changes
  were made for this report, and the live database was not queried.

## Status and evidence rules

- The roadmap phase names below come from SRS v1.0, §10,
  `BLACKX SOFTWARE REQUIREMENTS SPECIFICATION.docx`.
- The SRS status is **Requirements Draft**. Requirements, design proposals and
  phase acceptance are not considered approved merely because implementation exists.
- The task-provided database state (listed migrations applied, inventory grants
  complete, Bar location present, no stock items or movements) is reported as context;
  it was not independently checked against PostgreSQL.
- A model, migration or test passing in isolation is not evidence that an end-user
  workflow or a roadmap phase is complete.
- This report does not authorize migrations, grants, production data creation or
  other database operations.

## Official roadmap

The SRS defines **five phases**, in this exact order:

1. **Phase 1 — Requirements and prototype**
2. **Phase 2 — January 2027 first usable release**
3. **Phase 3 — Inventory and operational controls**
4. **Phase 4 — Advanced financial and management functions**
5. **Phase 5 — Integrations and expansion**

The SRS §10.1 treats January 2027 as a target for the first usable release, not a
commitment to finish the entire system by then. It also identifies timely approvals,
hardware, development capacity, testing and management decisions as dependencies.

## Phase-by-phase status

| Phase | Completed / evidenced | Partially completed | Not started | Implemented, but not adequately tested or accepted |
|---|---|---|---|---|
| **1 — Requirements and prototype** | Approved Phase 1 technical foundation: modular Django project, PostgreSQL configuration, environment-separated settings, health check, templates/static configuration, logging and tests. Auth/account and employee foundations exist. Evidence: `DECISION_LOG.md`, `backend/config/settings/`, `backend/apps/core/`, `backend/apps/accounts/`, `backend/apps/employees/`. | SRS approval and full architecture approval are incomplete: SRS remains a Requirements Draft and `docs/architecture/TECHNICAL_DESIGN.md` describes the broader design as proposed. Basic account, employee, catalogue and inventory screens exist, but no accepted POS prototype or product/order-entry demonstration is evidenced. | Approved SRS; complete architecture approval; POS interface prototype; product/order-entry demonstration; management review and acceptance (SRS §10 Phase 1 deliverables). | No prototype/usability or management-acceptance evidence. Unit tests cover portions of auth, employees and catalogue, not Phase 1 deliverable acceptance. |
| **2 — January 2027 first usable release** | Individual accounts, login/password change, lockout, role groups, one-time Owner bootstrap command, employee CRUD, and catalogue category/product/option/price-history CRUD have code and unit tests. Evidence: `tests/unit/test_accounts.py`, `tests/unit/test_catalog.py`. | Auth/permissions and catalogue are foundations, not an operational POS. No approved initial business catalogue/prices or Product-to-StockItem link exists. The bootstrap command is tested, but whether the initial Owner was created is undocumented. | Shift opening/closing and attendance; bartender order entry; bills/open bills and responsibility; cash/M-Pesa settlement and duplicate-code protection; cash handovers/reconciliation; basic stock deduction; receipts; basic sales reports; offline/local POS operation. These are Phase 2 priorities in SRS §10. | Catalogue price history is tested in isolation, but there are no bills to verify price snapshots across price changes. Order, payment, cash and offline acceptance flows have no end-to-end tests because these workflows are not implemented. |
| **3 — Inventory and operational controls** | The current task reports `inventory.0001_initial` and `0002` applied and `Bar` exists (`id=1`); no stock items or movements exist. Code provides location, stock item and movement models, on-hand ledger aggregation, manager-authorized opening stock, one opening per item, idempotent retries, atomic audit logging and movement protections. Stock item creation selects an already-configured location. Evidence: `backend/apps/inventory/`, `tests/unit/test_inventory.py`. | **Current development focus.** The foundation supports item creation and opening stock, not full inventory operations. No catalogue-product link or initial stock mapping exists. | SRS Phase 3 features: keg volume tracking, supplier/delivery management, daily counts, approved adjustments, wastage/returns, stock handovers, low-stock alerts and weighted-average costing (WAC). The further implementation sequence is in `docs/operations/PHASE3_INVENTORY_PLAN.md`. | Latest recorded inventory tests cover opening-stock idempotency, conflicts, concurrency, transaction failure, permissions, constraints and isolated PostgreSQL privilege checks. They do not test delivery, sale deduction, counts, adjustments, returns, WAC, handovers or kegs because those services do not exist. Isolated PostgreSQL checks are not live DBA verification. |
| **4 — Advanced financial and management functions** | No Phase 4 business workflow is established. Account/catalogue/inventory audit events are foundations, not the Phase 4 financial and management deliverables. | Expense requirements are recorded in `docs/DECISION_LOG.md`, but expense implementation does not exist. | Detailed P&L, expense approvals, supplier balances/payment history, complimentary drink controls, advanced staff/cash/M-Pesa reports, remote management dashboard, configurable notifications and exports (SRS §10). | No phase-level tests; features are not implemented. |
| **5 — Integrations and expansion** | No Phase 5 integration or expansion feature is evidenced. | Empty adapter placeholders exist under `backend/apps/integrations/mpesa/`, `printer/` and `sms/`; these are not working integrations. | Automatic M-Pesa, KRA eTIMS, WhatsApp/email receipts, additional terminals, electronic drawer and multiple locations (SRS §10). | No integration/expansion tests because the features are not implemented. |

**Phase completion:** No entire roadmap phase is evidenced as completed or accepted.
Phase 1 foundation work and Phase 2 database migration/grants are milestones, not
completed phases.

## Current phase and sequencing

The current workstream is **Phase 3 — Inventory and operational controls**, at the
inventory-foundation stage. It has not reached deliveries, counts, WAC, keg management
or the other SRS Phase 3 workflows.

There is a sequencing conflict: `docs/architecture/TECHNICAL_DESIGN.md` §§11 and 13
place Phase 3 after Phase 2 acceptance, but Phase 2 is not feature-complete or accepted.
Development status records Phase 3 as authorized; authorization is not Phase 2
acceptance or Phase 3 completion. The owner should explicitly confirm whether to
continue Phase 3 work before the Phase 2 gate or return focus to the first usable
release.

## Work remaining for Phase 3

1. Resolve Product/StockItem identity, cardinality, canonical unit/precision and any
   historical mappings. Record explicit mappings; do not infer them. See
   `docs/operations/PHASE3_CATALOGUE_INVENTORY_OWNER_DECISIONS.md` and
   `docs/operations/PHASE3_CATALOGUE_OWNER_DECISION_GAPS.md`.
2. Obtain owner decisions on stock deduction timing, reservation/cancellation,
   negative stock, verifier/self-approval policy, and WAC/COGS treatment for returns,
   wastage and complimentary consumption.
3. Implement supplier and delivery workflows, packaging conversion, WAC, physical
   counts and approved adjustments, wastage/breakage/eligible returns, stock handover,
   keg lifecycle/variance and low-stock alerts.
4. Add focused unit and PostgreSQL migration/constraint tests for each workflow, plus
   end-to-end acceptance coverage for inventory invariants and approvals.
5. Complete and accept Phase 2 first, or obtain an explicit owner-approved change to
   the sequencing gate.

Do not create a stock item or opening movement until management provides approved
product mapping and actual opening values.

## Owner decisions and blockers

### Decisions recorded as open

- Initial products, categories, SKU/code identity, sizes, selling options and prices.
- Stock-to-product relationship, stock units/precision, historical data mapping and
  recipe/composite handling.
- Stock reservation/deduction event, cancellation/return treatment, negative-stock
  policy and verifier/self-approval policy.
- WAC/COGS treatment for sales, returns, wastage and complimentary consumption.
- Final role/permission matrix, shift/business-day boundaries and approval rules.
- Local/cloud topology, data authority/conflict policy, offline permission behavior,
  local runtime/database and backup approach.
- Tax rules, currency/rounding, legal/privacy/retention, backup retention and RPO/RTO.
- Hardware/printer/UPS, hosting/remote access, notification and future M-Pesa providers.

### Development blockers

- Most Phase 2 order, bill, payment, shift, cash, receipt, reporting and offline
  workflows are absent.
- Catalogue/inventory integration is blocked by explicit product, unit and mapping
  decisions.
- Local/offline/cloud topology and conflict authority remain undecided.
- No accepted Phase 1 prototype or Phase 2 acceptance evidence exists.
- Hardware, tax, printer and deployment plans remain open.
- Initial Owner bootstrap completion must be confirmed before operational use; do not
  create another Owner without first verifying status.

### Documentation conflicts

Current-state documents do not all agree:

- `README.md` says business models/migrations are absent.
- `docs/operations/PHASE2_DATABASE_AND_OWNER_BOOTSTRAP.md` describes an earlier
  public-schema/role state and says Phase 3 is not started.
- `docs/operations/PHASE3_CATALOGUE_FOUNDATION_IMPLEMENTATION_PLAN.md` says the
  catalogue app does not exist and is planning-only.
- Historical sections in `docs/DEVELOPMENT_STATUS.md` and
  `docs/operations/PHASE3_INVENTORY_PRODUCTION_READINESS_AUDIT.md` contain earlier
  migration/test states.

Treat these as historical unless reconciled with current authorized evidence. The
current task reports the accounts, catalogue, employee and inventory migrations and
inventory grants complete; this report did not connect to PostgreSQL to reverify that
claim. Do not repeat completed database setup.

## Completed component work and unresolved test gaps

- **Auth/employee:** Unit tests cover login lockout, password changes, bootstrap,
  employee CRUD and roles. Actual Owner bootstrap state, full deployment/role lifecycle
  acceptance, PIN/sensitive-action authorization and shift-based operational roles
  remain unresolved or unimplemented.
- **Catalogue:** `tests/unit/test_catalog.py` has 14 tests covering CRUD, constraints,
  prices and role access. No bill/payment workflow exists to test immutable sale-price
  snapshots. Product identity, SKU, base units and product-stock relationship remain
  open.
- **Inventory:** `tests/unit/test_inventory.py` has 23 tests covering location
  assignment, opening-stock idempotency, conflicts, atomicity, permissions, constraints,
  PostgreSQL runtime privilege checks and concurrent replay. Future movement workflows
  are not tested because they are not implemented. PostgreSQL results are from the
  isolated test database, not production.
- **Audit:** `AccountAuditEvent` has instance-level immutability methods; bulk
  ORM/database changes bypass Python guards. Runtime grants are intended to provide the
  database boundary, but production effective privileges were not queried in this
  audit.

Only `tests/unit/` contains substantive tests. `tests/integration/` and
`tests/acceptance/` contain placeholders; no system acceptance evidence exists for the
POS release.

## Recommended next task

Prioritize a **Phase 2 first-usable-release gap and owner-decision gate**, not further
Phase 3 expansion. Confirm Owner-bootstrap status without creating another Owner.
Obtain decisions for initial catalogue/prices, product-stock units and basic deduction
timing, shift-role assignment, local/offline topology and tax/printer requirements.
Then implement the critical path:

1. Shifts and attendance.
2. Sales, orders and bills.
3. Payments, including full settlement, mixed cash/M-Pesa and duplicate-reference
   prevention.
4. Approved basic stock deduction.
5. Cash reconciliation.
6. Receipts and basic reports.
7. Offline operation and acceptance tests.

Do not start Product–StockItem integration until the explicit data map and unit
decisions are approved.

## January 2027 first usable release

The target is **high risk**: core Phase 2 order, bill, payment, shift, cash, receipt,
report and offline workflows are absent, while the target is near. A responsible path:

1. Immediately freeze and approve the minimum Phase 2 release scope and required
   decisions; do not silently waive SRS priorities.
2. Confirm Owner account status and hardware/printer availability; resolve the release
   architecture and offline acceptance approach.
3. Build the order-to-settlement path with audited waiter/bartender/shift
   accountability, mixed cash/M-Pesa full settlement and duplicate-reference
   prevention.
4. Implement approved basic stock deduction and cash reconciliation, then receipts and
   basic reports.
5. Run realistic PostgreSQL-backed integration/acceptance tests and
   offline/restart/recovery tests; verify backups, restore, permissions and production
   deployment readiness.
6. If approvals, capacity or acceptance evidence cannot fit the date, communicate a
   revised release date or formally narrow/resequence scope with owner approval. Do not
   declare the system usable based on migrations or model presence.

## Latest recorded test evidence

These checks were run for the 2026-12-17 inventory foundation checkpoint:

- `python backend\manage.py test tests.unit --settings=config.settings.test` —
  **57 tests, 55 passed, 2 PostgreSQL-only skipped; OK**.
- `python backend\manage.py test tests.unit.test_inventory --settings=config.settings.test_postgresql --keepdb` —
  **23/23 passed; OK**, using the isolated `blacx_pos_test_runner` test database.
- `python backend\manage.py check --settings=config.settings.test` —
  **No issues**.
- `python backend\manage.py makemigrations --check --dry-run --settings=config.settings.test` —
  **No changes detected**.

No live database, migration or grant operation was performed. These results do not
prove live database status, production grants, phase acceptance, offline capability or
January release readiness.
