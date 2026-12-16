# BLACX POS Technical Design Document

**Status:** The overall technical design remains proposed. Python/Django, PostgreSQL and the modular/template/static project foundation are approved for Phase 1 only as recorded in `DECISION_LOG.md`; other proposals remain unapproved unless separately recorded.
**SRS basis:** Version 1.0, Requirements Draft
**Architecture basis:** `ARCHITECTURE_OVERVIEW.md`, `MODULE_BOUNDARIES_AND_DATA.md`, `OFFLINE_AND_SYNC.md`

This document translates the draft SRS requirements and proposed architecture into a proposed implementation design. It does not treat those proposals or open decisions as approved. The source-of-truth order in `PROJECT_OVERVIEW.md` remains in effect.

## 1. SRS-stated requirements and project context

The SRS is status `Requirements Draft`. The items below are SRS-stated requirements or project constraints; they are not reclassified as owner-approved merely because they are repeated in this design.

- The initial deployment has one active bartender POS terminal and one stock location.
- The bar must continue its core workflows during internet outages.
- Management must have remote access when connected to the internet.
- The system must support individual employee accounts and shift-based roles.
- The initial POS supports cash and manual M-Pesa only.
- M-Pesa transaction codes must not settle more than one bill.
- Customer settlement is full-balance only; deposits and partial settlement are excluded.
- Existing bill prices and responsibility history survive shift closure.
- Complimentary transactions require approval and reduce stock but are not collected sales revenue.
- Wastage, returns and stock adjustments must preserve reasons and approvals.
- Inventory valuation is weighted average cost.
- Known keg wastage and unexplained keg variance must remain separate.
- Financial, payment, stock and audit records must not be silently deleted or overwritten.
- Thermal receipt printing and SMS receipts are initially in scope, subject to provider and hardware confirmation.

The following technology and implementation choices remain proposals:

- Bootstrap and HTMX UI.
- Browser/PWA POS interface.
- Local-first runtime with a controlled cloud synchronisation service.

## 2. Proposed system architecture

### 2.1 Logical components

```text
Touchscreen POS / Management browser
                    |
          Django application
                    |
        +-----------+-----------+
        | Application services  |
        | permissions and rules |
        +-----------+-----------+
                    |
          PostgreSQL database
                    |
     Transactional outbox and sync
                    |
          Cloud Django API
                    |
        Remote management database
```

The Django application should be a modular monolith for the initial release rather than microservices. Views and templates invoke application services; services enforce business rules and open database transactions; models and database constraints provide the final integrity boundary.

External hardware and providers are adapters:

- Printer adapter for ESC/POS or the selected 80 mm/58 mm printer.
- SMS adapter for receipt and notification delivery.
- M-Pesa adapter interface for the future API, even though initial reconciliation is manual.
- Future eTIMS adapter.
- Backup provider and cloud transport adapters.

### 2.2 Django application boundaries

| Application | Responsibility | Does not own |
|---|---|---|
| `core` | Currency, settings, stable identifiers, locations, common value objects | Product or transaction business rules |
| `accounts` | Authentication, PINs, sessions, password/security events | Employee employment profile |
| `employees` | Employee lifecycle and employee profile | Login authentication implementation |
| `shifts` | Shift opening/closing, team confirmation, overlap control | Attendance clock events |
| `attendance` | Clock-in/out and audited attendance corrections | Employee permission assignment |
| `catalog` | Categories, products, selling options, historical prices | Order totals or inventory transactions |
| `sales` | Bills, order items, cancellations and combined bills | Payment components and payment balance mutation |
| `payments` | Cash/M-Pesa settlement, components, tips and corrections | Cash drawer expected balance calculation |
| `cash_management` | Float, handovers, movements, counts and reconciliation | Customer bill settlement |
| `inventory` | Stock locations, balances, stock ledger and WAC | Supplier or expense accounting |
| `kegs` | Keg sessions, serving deductions, known wastage and variance | General inventory ledger |
| `suppliers` | Suppliers, deliveries, invoices and balances | Expense reporting |
| `expenses` | Expense submission, approval and payment | General supplier balance |
| `approvals` | Generic approval requests and decisions | Domain-specific validation |
| `audit` | Append-only audit events and security/reconciliation history | Mutable correction data |
| `reports` | Read-only aggregations and report definitions | Source transaction mutation |
| `receipts` | Receipt records, rendering and delivery attempts | Printer or SMS transport |
| `notifications` | Notification rules, channels and delivery attempts | External delivery transport |
| `sync` | Stable IDs, outbox, acknowledgements, conflicts and sync cursors | Business transaction implementation |
| `integrations` | Provider/printer/eTIMS adapter interfaces | Core POS rules |

The `sales`, `payments`, `inventory`, `cash_management`, `kegs` and `approvals` applications depend on shared identity and result objects but must not directly mutate one another's source records. A domain service or database transaction should coordinate them and create audit/outbox records atomically.

## 3. Proposed database design

PostgreSQL is approved for the Phase 1 project foundation. Its local runtime and cloud topology remain open decisions. UUID primary keys and independent offline ID generation are design proposals, not part of the Phase 1 approval.

### 3.1 Shared and identity entities

- `Device`: stable POS or management device identity, status and software version.
- `Employee`: identity, employment status and account linkage.
- `UserAccount`: Django-auth-compatible account; exactly one active employee/person association where individual login is required.
- `Role`: waiter, bartender, manager or future role.
- `Permission`: stable permission code.
- `RolePermission`: default role-to-permission mapping.
- `EmployeePermission`: grant/revoke record with effective and expiry timestamps.
- `EmployeeRoleAssignment`: employee/role association scoped to a shift or temporary period.
- `BusinessSetting`: typed configuration for tax, screen lock, complimentary limits and approval rules.

Permissions must be evaluated server-side using effective role and individual grants.

### 3.2 Staff operations

- `Shift`: `UUID`, terminal/device, bartender, start/end, status, business date policy and opening/closing timestamps.
- `ShiftEmployee`: employee, shift, recorded role and actual-substitution metadata.
- `AttendanceEvent`: employee, shift, clock-in/clock-out event, timestamp and correction link.
- `AttendanceCorrection`: original event, corrected timestamp, reason, actor and approval.
- `CashFloat`: shift opening float and optional closing movement.

Constraints:

- Only one active shift per single POS device initially.
- Shift overlap exceptions require an authorised exception record.
- Every attendance and shift event references an employee account and recording actor.
- Closing does not require zero outstanding balances.

### 3.3 Catalogue and sales

- `ProductCategory`: code/name/status.
- `Product`: category, name, unit, active status and stock-tracked status.
- `ProductSellingOption`: product, option name, volume/quantity, price and stock deduction.
- `PriceHistory`: product option, previous/current price, effective timestamp, actor and approval.
- `Customer`: optional registered customer profile.
- `Bill`: stable ID/reference, optional customer, responsible waiter, entered-by bartender, shift, status and totals.
- `BillItem`: product, selling option, quantity, unit price snapshot, tax snapshot, value and status.
- `BillItemHistory`: original item data and change/cancellation details.
- `BillPaymentLink`: bill-to-payment relationship, supporting mixed settlement.
- `BillSettlementGroup`: stable combined-bill settlement identifier and date/actor context.
- `BillSettlementAllocation`: parent settlement/payment, source bill and amount applied.
- `StockReservation`: source bill item, selling option, reserved quantity and status.
- `StockDeduction`: source bill item or keg movement, stock movement and quantity consumed.

Constraints:

- `BillItem.unit_price` and bill totals use `Decimal`.
- Bill items preserve quantity and price at transaction time.
- A paid or cancelled bill cannot accept a partial settlement.
- Partial settlement models are prohibited at the data layer and domain layer.
- A bill cannot change responsible waiter or original shift merely because it carries across shifts.
- A combined settlement creates allocations against the original bills but never rewrites bill ownership.
- Bill totals, payments, allocations and stock deductions use separate fields and must not reuse one amount for a different meaning.

### 3.4 Payments and cash

- `Payment`: stable ID/reference, settlement group context, status, amount tendered, amount applied, change returned, recorded actor/time and source device.
- `PaymentComponent`: payment method, amount tendered, amount applied and source record.
- `PaymentAllocation`: source bill and amount applied by the parent payment.
- `MpesaPaymentDetail`: mandatory transaction code, sender name, amount and verification details.
- `MpesaSettlementAllocation`: M-Pesa payment component and exactly one source bill allocation; transaction-code uniqueness applies here.
- `Tip`: separate staff-tip record with employee recipient, amount and source/context where available; excluded from bill totals and pub revenue.
- `PaymentCorrection`: original payment/component values, corrected values, reason, actor and approval.
- `CashHandover`: waiter, receiving bartender, amount, bill link, and timestamps.
- `CashMovement`: category, amount, direction, participant, reason and source transaction.
- `CashReconciliation`: shift, float, direct customer cash received, waiter handovers received, change returned, cash paid out, outstanding waiter-held cash, staff-tip cash held/paid out as a separate custody balance, expected shared-drawer amount, actual drawer amount and variance.
- `CashVarianceExplanation`: reconciliation, amount, reason and approving/confirming users.

Constraints:

- M-Pesa transaction codes use a PostgreSQL unique constraint for settlement use.
- Payment component tendered amounts sum to `Payment.amount_tendered`; payment component applied amounts sum to `Payment.amount_applied`; `PaymentAllocation.amount_applied` values also sum to `Payment.amount_applied`.
- For every selected source bill, its allocation must equal that bill's full outstanding balance; partial settlement is not allowed.
- Cash tendered may exceed cash applied only when the permitted change process records the difference as change returned. An ordinary M-Pesa component's tendered amount must equal its applied amount.
- A settled payment cannot be changed by ordinary update; it is reversed or corrected by a separate immutable/correction record.
- Tips must not feed sales revenue or bill balance calculations.
- Tips are recorded separately and are excluded from payment tendered/applied totals.
- Handover records are internal transfers and must not be added to customer sales again.
- Mixed settlement requires separate cash and M-Pesa components.
- `amount_tendered` may exceed `amount_applied` only for a method whose approved tender/change or refund rules permit an excess.
- For a permitted cash overpayment, `amount_applied + change_returned` must equal cash tendered.
- The sum of all allocation `amount_applied` values must clear the complete outstanding balance of every selected source bill.
- Sales totals increase only by bill amounts applied, never by overpayment, change or tips.
- A tip is neither bill tendered amount, bill applied amount nor pub revenue. Any physical tip cash held in the drawer is tracked separately as employee custody, not as business cash received.

### 3.5 Inventory

- `StockLocation`: initially one bar location.
- `StockItem`: location, product, tracked quantity and WAC.
- `StockMovement`: location, product, movement type, quantity, unit cost, source record, reason and actor/time.
- `StockBalanceSnapshot`: periodic balance snapshot or reconciliation support, where required.
- `Delivery`: supplier, recorder, verifier, invoice/reference and timestamp.
- `DeliveryLine`: purchased packaging, conversion quantity, unit cost and received quantity.
- `StockCount`: location, counter, expected quantity and counted quantity.
- `StockAdjustment`: stock item, original/proposed quantity, reason, recorder, approver and status.
- `StockHandover`: outgoing bartender, incoming bartender, expected/counted quantities and confirmation status.
- `WastageRecord`: product, quantity, type, reason, reporter, approver and source.
- `ReturnRecord`: original bill, product, condition, quantity, reason, bartender and eligible restoration amount.
- `ComplimentaryTransaction`: bill/order line, product, quantity, approver, bartender, reason and cost snapshot.

Constraints:

- Quantities use decimal or integer base units; volume is represented in millilitres with precision suitable for configured serving options.
- Stock movements have a unique stable ID and source ID.
- Adjustments and wastage cannot reduce stock before approval.
- Approved stock deductions create one matching movement and source transaction.
- Purchase receipts update inventory quantity, inventory value and WAC atomically.
- Consumption or sale reduces quantity and inventory value using the applicable WAC snapshot and recognises COGS; it does not independently recalculate WAC.
- Eligible returns create a positive stock movement only when approved under the return rules.

### 3.6 Kegs

- `Keg`: stable physical keg ID, brand/type, capacity, purchase cost and status.
- `KegSession`: keg, start volume, bartender, opening time, closing time and status.
- `KegMovement`: session, serving volume, sale return or known wastage reason.
- `KegCompletion`: confirmed remaining/empty state, known wastage and unexplained variance.

Unexplained variance is stored as a calculated operational value, never as theft or spillage.

### 3.7 Suppliers and expenses

- `Supplier`: contact and status details.
- `SupplierInvoice`: supplier, reference, amount, status and invoice date.
- `SupplierPayment`: invoice, method, amount, reference and recorded actor.
- `ExpenseCategory`: configurable category and, where useful for reporting, category group.
- `Expense`: category, amount, method, reference, attachment, recorder, approver and status.
- `ApprovalRequest/ApprovalDecision`: domain entity type/id, requested/deciding user, status, limits and reason.

#### Owner-approved expense requirements

Expense management must support the following owner-approved categories and recorded details:

- **Maintenance:** particular/description, date, labour cost and total cost; examples include sink repairs.
- **Recurring:** water, sewage, soap, tissues and other configured recurring expenses.
- **Miscellaneous:** Karao Police, Kanjoo and Authority.

Expense categories must be available to financial reports. These requirements do not establish expense approval thresholds or the accounting presentation of individual category groups; those remain open decisions. The eventual schema and migrations must preserve the recorded expense details and existing audit requirements.

### 3.8 Audit, notifications and synchronisation

- `AuditEvent`: actor, action, entity type/ID, before/after values, reason, timestamp and approval where applicable.
- `SecurityEvent`: account lock, unlock, login failure and sensitive-action events.
- `Notification`: event type, recipient, severity, channel, status and acknowledgement.
- `SyncOutbox`: stable event ID, aggregate type/ID, operation, payload/version, created device/time and sync status.
- `SyncAttempt`: event, transport attempt, response, error and timestamps.
- `ProcessedSyncEvent`: cloud-side stable event ID and result.
- `SyncConflict`: local/cloud versions, event type, detected details and review status.
- `SyncCursor`: device/source cursor and last acknowledged position.

Audit events should be append-only through application permissions and database restrictions where available.

## 4. Transaction boundaries

Every financially or physically significant operation must be a database transaction:

1. Validate permissions and current state.
2. Lock the affected bill, payment reference, stock item or shift row.
3. Apply domain mutations.
4. Create audit and outbox records.
5. Commit once.

### 4.1 Cross-module atomic operations

The following operations commit as one PostgreSQL transaction:

| Operation | Records committed atomically |
|---|---|
| Create order/bill | Bill, bill items, item history, responsible waiter/shift snapshot, stock reservation, audit event and outbox event |
| Modify order item | Before/after item history, changed quantity/value, stock reservation/previous reservation changes, audit event and outbox event |
| Cancel unconsumed item | Item cancellation record, reason, stock reservation release, no stock movement, notification intent, audit event and outbox event. If the item was already consumed, it cannot use ordinary cancellation and must follow the separate eligible-return or wastage workflow. |
| Confirm served/consumed item | Bill item consumed state, stock deduction/movement, keg or spirit deduction where applicable, COGS/WAC source, audit event and outbox event |
| Return eligible item | Return record, bill item reference, stock restoration movement, audit event and outbox event |
| Record wastage | Wastage record, approval result, stock movement only after approval, audit event and outbox event |
| Record stock delivery | Delivery/header and lines, conversion quantities, stock movements, WAC recalculation, audit event and outbox event |
| Adjust stock | Proposed adjustment, approval, stock movement only if approved, audit event and outbox event |
| Handover stock | Handover header, both employee identities, physical counts, variance, audit event and outbox event |
| Receive cash payment | Payment, payment component, payment allocation, bill applied amount, bill status, change movement, cash movement, audit event and outbox event |
| Receive M-Pesa payment | Payment, M-Pesa detail, unique transaction-code validation, payment allocation, bill status, audit event and outbox event |
| Receive mixed payment | Parent payment, cash/M-Pesa components, tendered/applied/change values, allocations, bill statuses, cash movement, audit event and outbox event |
| Combine bills for settlement | Settlement group, source bill allocation rows, parent payment/components, full-balance validation for every source bill, source-bill statuses, audit event and outbox event |
| Correct payment | Original payment remains, correction record, affected bill balances, correcting cash/M-Pesa effect, approval/PIN result, audit event and outbox event |
| Open/close shift | Shift state, team/role records, opening float or closing reconciliation, count confirmations, variance explanations, attendance state, audit event and outbox event |
| Record complimentary | Complimentary transaction, approval, bill/order line, stock movement, cost snapshot, audit event and outbox event |
| Record expense/supplier payment | Expense or supplier payment, approval state, cash/bank movement and supplier balance where applicable, audit event and outbox event |
| Open/finish keg | Keg session state, opening/known wastage/closing values and stock/keg movements, audit event and outbox event |

The outbox event is committed with its source operation. Printer output and SMS/WhatsApp delivery are intentionally outside the business transaction and are represented by receipt/notification attempts after the transaction commits.

PostgreSQL `SELECT FOR UPDATE`, row locks and database constraints prevent concurrent settlement or stock mutation from producing inconsistent totals. Aggregate source IDs are unique. Synch/retry replay uses the stable event ID and must never execute these operations twice.

### 4.2 Stock deduction timing — proposed recommendation

The SRS requires stock movement for sold products, but it does not specify the operational event that marks consumption. The implementation should not deduct stock merely because a bill is open and the item may be cancelled.

The proposed recommendation is:

1. On bill-item commit, create a `StockReservation` and an audit/outbox record but do not create a stock movement.
2. Reserve the configured stock quantity for tracked items. A reservation prevents accidental overselling when practical and still does not change the physical stock ledger.
3. When the bartender confirms that the item has been served/consumed, convert the reservation into exactly one `StockDeduction` and `StockMovement` in the same transaction.
4. If an unserved item is cancelled, release the reservation. No stock movement occurs and no stock is restored.
5. If a product has already been deducted and is later cancelled or returned, ordinary cancellation is prohibited; the item follows the return/wastage workflow. Only unopened eligible returned products create a positive stock movement.
6. If a serving state must be recorded before payment, COGS, stock deduction and the completed sale remain attributable to the committed bill item. Payment later changes only financial settlement state.

This timing is a technical proposal, not an SRS-approved rule. It requires explicit approval because it changes the operational meaning of "sold" and the point at which reservation becomes deduction.

### 4.3 Duplicate deduction prevention

Every bill item has one reservation and at most one successful consumed/deducted source record. `StockDeduction.bill_item_id` and stock movement source ID are unique.

The deduction transaction:

- locks the bill item and stock item;
- rejects a second consumed/deducted transition;
- creates one stock movement and one COGS/WAC effect;
- appends one audit event and outbox event.

Outbox replay is idempotent and does not call the deduction service a second time.

### 4.4 Cross-module invariant recheck

The design prevents duplicate or inconsistent records through the following invariants:

- One bill item has one active reservation and at most one consumed/deduction source record.
- One stock movement has a stable source ID and a unique source movement key.
- One payment parent has one allocation set; an allocation is never recalculated in a separate transaction.
- A bill has at most one active settlement allocation per payment/source-bill pair.
- A single M-Pesa code has at most one source-bill settlement allocation.
- Reapplying the same outbox event returns the original processed result and performs no second mutation.
- A source transaction, audit event and source outbox event commit together; a failed commit rolls all three back.
- Audit and outbox writes are outside printer/SMS delivery and do not depend on provider success.
- Corrections create separate original/correction records and recalculate projections in the same transaction.
- COGS and stock inventory value are derived from the source stock movement and are not independently updated by separate bill/payment code.

### 4.5 Stock quantity states

Tracked stock uses three separate quantities:

- **Physical stock:** quantity established by deliveries, served consumption, returns, wastage, adjustments and counts.
- **Reserved stock:** quantity committed to active, unconsumed bill items and not yet deducted from the physical ledger.
- **Available stock:** `physical stock - reserved stock`, after applying approved stock movements.

Physical stock and available stock must never be used as the same field. Reserved stock is not COGS and is not a stock purchase or sale.

Reservation rules:

- Creating or modifying a bill item reserves the item's configured quantity.
- An unconsumed cancellation releases the full eligible reservation and creates no stock movement.
- A modified item replaces or reduces the original reservation atomically, preserving item history.
- Paying a bill does not release or change a reservation; it remains reserved until the item is confirmed served/consumed or cancelled.
- An abandoned open bill keeps its reservation for the recommended operating period pending approval; the bill does not automatically become cancelled and no stock is automatically restored solely because time passed.
- A separate shift-close or management review may cancel an abandoned item and release the reservation only through an authorised cancellation workflow.
- The final policy for automatic reservation expiry or abandoned-bill review is an open owner decision. Until approved, no automatic release should occur.

Only the assigned/active bartender or an employee with an explicitly approved `stock.consume.confirm` permission may confirm consumption. Counter sales follow the same permission. A consumed confirmation requires:

- a lock on the bill item;
- the item to be in a reservable unconsumed state;
- exactly one consumption source ID;
- the configured quantity and applicable WAC snapshot;
- audit and outbox records in the same transaction.

Retrying confirmation for the same source ID returns the existing result. A second non-idempotent request is rejected rather than creating a second movement or COGS entry.

## 5. Offline-first architecture

### 5.1 Local persistence

The initial POS must use a durable local PostgreSQL-compatible or PostgreSQL runtime approved for the Windows environment. The local database is the authority for the single POS terminal during outages.

No local write is considered complete until the database transaction commits. The browser receives a success response only after commit.

Local storage must retain:

- Complete business transactions.
- Stable UUIDs and human-readable references.
- Outbox events.
- Sync status and attempts.
- Audit history.
- Cached, permission-controlled catalogue data and configuration.

### 5.2 Windows local database options — proposed comparison

| Option | Installation and maintenance | Offline reliability | Backup/recovery | Upgrade burden | Sync compatibility |
|---|---|---|---|---|---|
| SQLite with embedded Django | Lowest install burden; no database service to administer | Good for one process, but filesystem locking and crash recovery require careful design; less suitable for multiple concurrent Django workers | Simple file copying is not safe for consistent live backup; use snapshot or backup API; restore is conceptually simple | Application migrations are manageable | PostgreSQL-to-SQLite schemas and concurrent semantics may drift; sync can be maintained through event IDs, but large SQL feature differences add rework |
| PostgreSQL local Windows service | Higher install burden; installer, service account, firewall and Windows service administration | Strongest proposed transactional and constraint support; proven crash recovery and row locking | `pg_dump`/base backups, point-in-time options and tested restore; more operational steps | Controlled major/minor upgrade process required | Best compatibility with cloud PostgreSQL; schemas and constraints can remain aligned |
| SQL Server Express | Microsoft-oriented installer and Windows integration; licences/features/size limits require review | Strong transactions and crash recovery | Native backup/restore tooling and SQL Server maintenance | Django model support and migrations require appropriate dependencies; upgrade/edition complexity | Cloud is likely PostgreSQL, so database compatibility and type/migration differences remain |

**Recommended proposal:** install PostgreSQL as a Windows service on the initial POS, use the same engine locally and in the cloud, and deploy Django as a separately managed local service. PostgreSQL can enforce duplicate M-Pesa codes, outbox identities and aggregate locking consistently at both tiers.

The Phase 1 foundation uses the pinned Psycopg 3 Django driver. The exact Windows installer, PostgreSQL version and local service packaging remain proposed and require approval. SQLite is test-only and must not be treated as the production database without an explicit data-loss, concurrency and backup review. SQL Server is not recommended unless the project accepts a multi-engine deployment.

The local database must use:

- encrypted storage or encrypted device volume where practical;
- WAL/transaction-log backup and regular logical backups;
- application migrations with pre-migration backup and rollback/recovery procedure;
- controlled service startup and safe Windows shutdown;
- disk-space, PostgreSQL log and failed-backup monitoring.

### 5.3 Record ownership and write authority

The following matrix is the proposed design, not an approved authority model.

| Record category | Normal connected operation | Internet outage | Reconnection/conflict rule |
|---|---|---|---|
| Catalogue and product definitions | Cloud/management is authoritative; write only by authorised management | Local cache is read-only; no offline configuration changes unless a separately approved exception is activated | Sensitive offline edits require conflict review; cloud version wins only for explicitly approved merge rules |
| Selling options and prices | Cloud/management is authoritative; manager approval required | Existing effective price snapshots remain usable; new price versions require online approval under the proposed policy | A conflict preserves both price histories; existing bill snapshots are never rewritten |
| Employee accounts and identities | Cloud/management is authoritative | Local cache may authenticate already-provisioned employees; account changes do not propagate locally | Last-known secure snapshot remains until cloud acknowledgement; lock/unlock and permission changes require documented authority |
| Employee roles and individual permissions | Cloud/management is authoritative; all changes audited | Read-only cache is used to enforce cached effective permissions; new or revoked sensitive permissions may not be assumed during outage | Permission change events are security-sensitive and conflict/lag must fail closed for newly sensitive actions |
| Shifts and attendance | Local POS is authoritative for the one terminal during outage; remote management is read-only unless an explicit exception is approved | Local POS may open/close/confirm shifts and record attendance | Stable shift/attendance IDs are replayed; corrections create correction events, not overwrites |
| Bills and order items | Local POS and cloud receive the same stable transaction; while connected the local transaction remains the source until cloud acknowledgement | Local POS is authoritative; the cashier can create/modify/cancel within permissions | Source transaction is replayed with stable IDs; different payload for the same ID is a conflict |
| Payments and M-Pesa components | Local POS records the completed settlement and cloud receives an idempotent copy | Local POS is authoritative for the one terminal; duplicate code check uses the local database and unique constraint | Duplicate code use creates a conflict; no second bill is settled and no last-write-wins resolution |
| Cash handovers and reconciliations | Local POS is authoritative for the shift; management may review or authorise corrections | Local POS records all movements and variance | Corrections create new records and are reconciled by authorised resolution |
| Inventory and stock movements | Local POS is authoritative for local stock movements during outage | Sales, deliveries, adjustments, wastage and returns follow local permissions and approval cache | Independent movements remain events; only conflicting aggregate state or already-corrected source records enter conflict review |
| Kegs | Local POS is authoritative for active local keg sessions during outage | Keg opening, serving, known wastage and finish remain available | Stable keg-session events are replayed; variance remains operational information |
| Corrections | Source device may submit only through approved permissions; correction authority is not delegated to ordinary UI updates | Local POS may create correction candidates for locally held records; cloud-sensitive corrections require approved offline policy | Corrections are append-only versioned events and require a recorded approver when required |
| Wastage, returns and complimentary | Local POS submits the transaction; approval comes from the cached approver policy or live approver | Wastage requires an existing approved decision or is queued; stock deduction waits until approval is present | Unapproved wastage/stock adjustment has no stock movement; conflicts never deduct stock silently |

Normal online operation does not give the cloud permission to overwrite a locally committed bill or stock event. Synchronisation copies and acknowledges immutable source events. Remote management may inspect, approve or create explicit correction events.

### 5.4 Transactional outbox

The local service creates an outbox row in the same transaction as each business transaction:

- `event_id`: UUID never generated by the cloud.
- `aggregate_type` and `aggregate_id`.
- `operation_type`.
- `payload_schema_version`.
- `source_actor_id` and `source_device_id`.
- `occurred_at` and `created_at`.
- `payload_digest`.
- `sequence`/logical ordering fields.
- `status`, attempt count and last error.

The sync worker sends events in stable order per aggregate, with HTTP idempotency keys. Receipts and non-business notifications must not be required for business transaction success.

### 5.5 Cloud receiver

The cloud receiver records every processed event ID before or in the same transaction as the applied aggregate mutation. Replaying a received event returns the original result and creates no duplicate record.

The receiver must validate:

- Device identity and service authorisation.
- Event schema and permitted operation.
- Actor and source time.
- Referenced aggregate existence.
- Business constraints and database uniqueness.

Processing acknowledgement is durable. Acknowledged events remain on the local device only as retained history until retention policy permits archival.

### 5.6 Idempotency

Idempotency keys include `event_id` and operation. Database unique constraints also enforce:

- M-Pesa transaction code for settlement.
- Stable bill/payment/stock/outbox IDs.
- Unique payment component and movement source references where applicable.

Retries never infer success from network timeout: the cloud receiver uses event IDs to determine whether the event was applied.

### 5.7 Conflict policy

Initial policy:

- Same stable ID with identical semantically relevant data: idempotent replay, no conflict.
- Same stable ID with different business payload: conflict.
- M-Pesa code used for a second bill: duplicate conflict, never both applied.
- Independent stock movements are not silently merged or cancelled.
- Corrections to already-synchronised transactions create new correction records and require authorised resolution.
- Offline configuration changes and online configuration changes require documented authority rules.
- No last-write-wins policy for payments, stock, audit or financial records.

Conflicts enter `SyncConflict` and are visible to authorised management. Resolution creates a versioned correction or rejection event, never a silent overwrite.

The approval stage must define local-vs-cloud authority for catalogue prices and employee permissions. Until approved, offline changes to these sensitive records should be restricted or require online confirmation.

## 6. Financial, stock and audit consistency

Offline operations must use snapshots and local records rather than live cloud values.

- Bill line prices are copied into `BillItem` at order time.
- Payment settlement validates the locally retained outstanding balance.
- Mixed payments are a parent payment plus separate components.
- Confirmed consumption creates the stock deduction and sale source movement in the same transaction; an open bill or reservation alone does not create COGS or a stock deduction.
- Keg sales deduct exact configured volume.
- Complimentary sales create stock movements and complimentary cost records but no sales revenue.
- Purchases increase inventory and WAC inventory value, not operating expense.
- COGS is determined at sale from the retained WAC policy and source sale.
- Handover amounts affect shift cash reconciliation only once; they are not customer revenue.
- Corrections add records and audit entries rather than deleting completed values.

The audit event is committed with the business mutation and outbox event. A completed transaction should never become visible to users while its audit and outbox work remain uncommitted.

### 6.1 WAC and COGS updates

The WAC calculation is separate from COGS:

- A purchase/delivery receipt increases physical quantity by accepted quantity.
- A purchase/delivery receipt increases inventory value by `accepted quantity * purchase unit cost`.
- WAC becomes `inventory value / physical quantity` after the purchase update.
- A sale or confirmed consumption decreases physical quantity and decreases inventory value by `consumed quantity * applicable WAC`.
- COGS increases by `consumed quantity * applicable WAC`.
- WAC does not change on a sale/consumption because no purchase cost is added.
- WAC is recalculated only after a cost-bearing purchase receipt or an owner-approved inventory-correction policy.
- Eligible stock returns, wastage and complimentary consumption use separate source records and WAC snapshots according to their approved accounting treatment.

The purchase and sale updates are atomic and include the movement, WAC snapshot, COGS record and audit/outbox entries. COGS must use the WAC snapshot applicable at the time of the sale/consumption transaction, while historical sale records retain the original unit cost separately from later WAC changes.

#### 6.1.1 Complimentary and wastage reporting treatment

FR-FIN-005 requires complimentary consumption to be disclosed separately and not double-counted. The proposed accounting presentation is:

- Normal sold products reduce inventory and contribute the applicable cost to normal COGS.
- Complimentary products reduce inventory and create a separate complimentary-cost amount.
- Complimentary cost is disclosed in financial reports but is not included in normal COGS and is not sales revenue.
- Wastage creates a separate wastage cost category and does not contribute to normal COGS or normal sales.
- Each consumed stock quantity is assigned exactly one mutually exclusive cost classification: normal sold COGS, complimentary cost, or wastage cost. The same quantity cannot appear in more than one category.
- Gross profit is `sales revenue - normal COGS`; complimentary cost and wastage are separately disclosed below gross profit or in an explicitly approved management report.

The exact accounting presentation, including whether complimentary and wastage costs affect operating profit, requires accounting validation before implementation.

### 6.2 Payment accounting fields

The payment model must preserve each amount for a different purpose:

- **Bill balance:** amount due on an individual bill before settlement.
- **Amount applied:** portion of tendered money allocated to reducing a bill balance.
- **Amount tendered:** money physically handed to the POS, including cash or M-Pesa amount represented by the customer.
- **Change returned:** cash returned to the customer and not applied to a bill.
- **Tip:** optional staff amount kept separately from pub revenue and bill settlement.

For one bill:

```text
cash tendered = cash applied + cash change returned
bill balance after payment = bill balance before payment - total amount applied
sales revenue = amount applied to completed sale, excluding change and tips
```

For a mixed settlement:

```text
cash applied + M-Pesa applied = full bill balance
cash tendered >= cash applied
change returned = cash tendered - cash applied
M-Pesa tendered = M-Pesa applied
tips are separate and do not appear in either applied amount
```

Cash overpayment is handled through `change_returned`; an M-Pesa excess must not be converted into cash change or silently applied as extra sales.

For ordinary settlement, an M-Pesa payment component is accepted only when the received amount matches the amount being applied to the selected bill or permitted source-bill allocation. If a manual M-Pesa amount exceeds the required amount:

- the ordinary settlement operation rejects the mismatch;
- no bill balance, stock or payment is changed;
- the excess is not posted as sales, tip or cash change;
- an authorised refund/refund-reconciliation workflow or other explicitly approved exception must create a separate record.

Any M-Pesa exception/reconciliation method is an open decision and must not be implemented as an automatic overpayment credit until approved.

Cash overpayment and tip fields must never increase the sales total or payment component applied to a bill. The database/domain rules enforce:

- `Payment.amount_tendered = sum(payment component tendered amounts)`. Separately recorded tips are not part of this sum.
- `Payment.amount_applied = sum(payment component applied amounts) = sum(payment allocation amounts)`.
- Every selected source bill's total allocation equals its full outstanding balance; no selected bill may be partially settled.
- `Payment.change_returned = cash tendered - cash applied`.
- `Bill.balance_after = Bill.balance_before - sum(all amounts applied to that bill)`.
- `Payment.amount_applied` cannot exceed the combined bills' outstanding balances.
- The combined settlement's allocation rows must fully reduce every selected source bill to zero; no allocation may leave a selected bill partially settled.
- Tendered amounts may exceed applied amounts only where the payment method permits change or another approved refund/exception process; ordinary M-Pesa settlement is not a cash-change mechanism.
- An ordinary M-Pesa component's tendered amount equals its applied amount and its allocation is to exactly one source bill. One M-Pesa code cannot settle multiple bills.

Ordinary PostgreSQL `CHECK` constraints can enforce local invariants such as non-negative amounts and `change_returned >= 0`. Cross-row conditions—such as payment component sums matching tendered/applied totals, allocation sums clearing all source bills, and payment totals not exceeding outstanding balances—require transactional domain-service validation, row locking and suitable database enforcement such as constraints on source rows, unique indexes, triggers or deferred constraints where practical.

**Open owner decision:** May a staff tip be recorded without an associated bill/payment, and what source/context must be captured in that case? Regardless of the answer, tips remain separate from bill settlement and pub revenue. Physical cash tips temporarily held in the shared drawer must be recorded as staff-cash custody, not as customer cash received, sales, or pub-owned drawer funds.

### 6.3 Combined-bill settlement

A combined settlement is a payment group, not a rewritten single customer account. Each source bill retains:

- original customer or customer description;
- responsible waiter;
- original bartender;
- original shift;
- bill number/reference and creation time;
- original item history and price snapshots;
- payment state and its payment history.

The settlement group records the combined operation and one allocation per source bill. The parent payment records amount tendered/applied/change. Payment components are still cash/M-Pesa. Source bills are fully settled only when their individual balance is reduced to zero by allocation.

#### M-Pesa uniqueness during combined settlement

The SRS rule is unchanged: one M-Pesa transaction code cannot settle more than one bill.

- An M-Pesa payment component may settle only one source bill, even inside a combined settlement group.
- `MpesaSettlementAllocation` contains exactly one M-Pesa payment component and exactly one source bill ID.
- The unique M-Pesa transaction-code constraint is evaluated across all settlement uses and is not bypassed by grouping.
- A combined settlement may use M-Pesa for one bill and cash for the remaining selected bills.
- More than one M-Pesa code may be used only if each code is linked to a different source bill.
- It is invalid to allocate the same M-Pesa code, or portions of it, across two source bills.
- Cash is not subject to this M-Pesa uniqueness rule and may allocate across multiple source bills.

Example: Bills A (KSh 1,000) and B (KSh 750) are combined. Code `ABC123` for KSh 500 may be allocated only to Bill A; cash may cover A's remaining KSh 500 and may also cover all or part of B, with B's remaining balance covered by cash or one unique M-Pesa code allocated only to B. If two M-Pesa codes are used, each code must be allocated to a different source bill. Every selected bill must be fully settled.

Combined settlement is rejected if:

- any source bill is already paid/cancelled;
- any source bill would be partially settled;
- the combined allocation would not clear every selected bill;
- tendered payments/components do not match applied and change totals;
- an M-Pesa code is already used for settlement.
- an M-Pesa code would be allocated to more than one source bill.

If the business later enables partial settlement, that is a separate policy change and must not be implemented by relaxing these current constraints.

### 6.4 Audit integrity and database protection

The proposed PostgreSQL protection is layered:

1. Application users have no direct database credentials; Django uses separate migration and runtime roles.
2. Runtime roles can insert source, outbox and audit records and call approved stored procedures/functions, but cannot update or delete immutable payment, stock movement, audit or completed-bill rows.
3. PostgreSQL triggers reject `UPDATE`/`DELETE` on append-only tables. Delete operations are represented by void/correction records where the SRS requires exceptional handling.
4. Correction tables reference and version the original record and contain old/new values, reason, actor and approval.
5. M-Pesa unique constraints and stable source IDs remain enforced independently of Django application code.
6. Django migrations run through a separate migration role and require backup/review where historical records exist.
7. Audit log review/export endpoints enforce `audit.view` permissions; ordinary POS users cannot access the audit table.
8. Database backup roles and service accounts use least privilege.

Django row-level object checks are not sufficient. The protected tables retain database-side constraints and triggers even if an application bug or compromised view attempts mutation.

Practical PostgreSQL implementation:

- Create a migration role used only by reviewed Django migrations. It owns schema DDL and can grant/revoke application privileges.
- Create a runtime role with `INSERT` for append-only and source/outbox tables, constrained `UPDATE` for explicitly mutable status tables, `SELECT` for reporting, and no `UPDATE`/`DELETE` privilege on immutable tables.
- Do not grant table owners or superuser database access to Django runtime settings.
- Append-only tables define a trigger that rejects `UPDATE` and `DELETE`. Enforcement is independent of the application's ORM permissions.
- Mutable status projections, such as bill status or shift status, are separate tables or columns that the runtime may update only through a controlled service. Source bill-item and payment-history rows remain append-only or correction-based.
- A correction inserts a new correction record, approval and audit event before a controlled projection is recalculated. There is no ORM delete or in-place overwrite of the original.
- PostgreSQL row security or separate schemas can reduce which runtime operations a compromised process can perform.
- Privileged database access uses a break-glass account held outside the application, requires a separate credential, and is logged in the database and audit system. It may create migrations or recovery actions but does not silently bypass the audit workflow.
- Database backups and restore roles do not receive application write privileges.

Example privilege classes:

| Role | Allowed actions |
|---|---|
| `migration_role` | Schema DDL, migration control, index/trigger creation |
| `runtime_role` | Transactional inserts/controlled status updates, no immutable update/delete |
| `report_role` | Read-only reporting access to approved projections/views |
| `backup_role` | Backup/restore tooling only |
| `break_glass_role` | Emergency privileged access, separately audited |

The scope of database immutability should be selected when migrations are designed:

- **Immutable:** outbox event, processed sync event, source audit event, completed stock movement and completed payment history.
- **Correction-based:** bill/item status, payment, stock balance, shift reconciliation and WAC source adjustments.
- **Mutable with history:** catalogue, active shift configuration and pending approval state.

The boundary is implemented as follows:

- **Original financial and stock events:** immutable append-only source records. Examples are accepted deliveries, consumed stock deductions, payments/components, M-Pesa settlement uses and COGS movements.
- **Corrections:** new records reference the original event by stable ID and retain old/new values, reason, actor and approval. Corrections do not delete or rewrite the original event.
- **Current projections:** bill status, payment balance, bill outstanding amount and stock balance may be recalculated as controlled projections from immutable events.
- `UPDATE` is permitted only on explicitly mutable status/projection tables. It is not permitted on immutable source or audit tables.
- Runtime database credentials cannot execute direct updates/deletes against immutable tables.
- Django migrations may add columns or remap projections only through the migration role and a reviewed migration plan.

Completed business and audit records are retained according to an owner-approved, legally compliant records-retention policy; no retention duration is assumed here. Archiving must preserve record integrity, correction history and audit linkage, and must not silently delete or overwrite records. Sync outbox rows, delivery attempts and operational logs may have separate retention policies, but those policies must not be applied to completed business and audit records without explicit approval and legal review.

## 6.5 Cash custody and handover accounting

Cash custody is recorded in four separate events; it must not be counted as customer sales more than once:

1. **Customer cash received:** the payment component records the amount applied and the employee/customer relationship. Direct counter payment is received into bartender custody; waiter-collected payment remains with the waiter until handover.
2. **Cash held by waiter:** a waiter custody balance or unresolved handover record identifies the unpaid transfer of physical cash. It is not yet cash held in the shared drawer and must not be included in expected drawer cash.
3. **Cash transferred to bartender:** `CashHandover` records outgoing waiter, receiving bartender, amount, timestamp and optional bill reference. This is an internal custody transfer, not new customer revenue or a second customer payment.
4. **Cash held in shared drawer:** a drawer/cash reconciliation movement records cash actually received into bartender custody. It increases the physical drawer balance once, regardless of whether it came from a direct payment or an approved handover.

Change returned is an outflow from bartender/shared-drawer custody. It is recorded separately through `Payment.change_returned` and must not be added to customer cash received or sales.

The explicit expected business-owned drawer-cash formula is:

```text
Expected business drawer cash =
    opening float
  + direct customer cash components received into the drawer
  + waiter handovers received into the drawer
  - change returned from the drawer
  - cash refunds
  - authorised cash expenses
  - authorised cash supplier payments
  ± other authorised drawer movements
```

When a waiter-collected payment is handed over, include the handover in the drawer formula rather than adding the original customer cash again. When the cash came directly from a customer to the bartender, include the direct customer cash component rather than adding a handover. The same physical amount may enter only one of those additions.

A physical drawer count may also include employee tips temporarily held for staff. Where such custody is permitted, record tip-cash received into the drawer and tip-cash paid out separately from the business cash movements:

```text
Expected physical drawer cash =
    expected business drawer cash
  + opening staff-tip cash custody
  + staff-tip cash received into drawer
  - staff-tip cash paid out from drawer
```

Tip custody is not pub revenue or business-owned cash. Reconcile business drawer cash and staff-tip custody separately; do not compare a physical count that includes staff tips directly to expected business drawer cash without accounting for those tips.

A closing reconciliation must also list outstanding waiter-held cash separately. Outstanding waiter-held cash is a custody variance to be resolved through handovers, not an additional source of expected drawer cash. Shortages/excesses are calculated between the physical drawer count and expected physical drawer cash, with staff-tip custody and business cash shown separately, then require explanation.

The owner must decide whether staff tips may be temporarily held in the shared drawer and how they are recorded and paid out. This design does not establish a tip entitlement, allocation, or custody policy.

## 7. Authentication and approval architecture

### 7.1 Authentication

Use Django's password authentication with secure password hashing and no shared accounts. Store PIN hashes separately or in a purpose-built credential record. Do not store PIN values in logs or audit before/after payloads.

Failed password/PIN attempts increment locking state. Five consecutive failures cause the account lock. Unlock requires an authorised recovery process.

The POS UI locks after configurable inactivity but does not close the shift.

### 7.2 Cached permissions and offline validity

The POS must cache a signed, permission-controlled snapshot containing:

- employee account status;
- effective role and individual permissions;
- shift-specific assignments;
- sensitive-action limits;
- snapshot issue time and expiry;
- issuing authority/device identity;
- signed permission version and revocation cursor when available.

The owner must approve the offline cache duration. Until approved, the safe technical default is fail closed for sensitive actions rather than applying an invented long-lived grant.

Proposed policy:

- Normal login and already-authorised POS functions may use a valid cached snapshot.
- Sensitive actions require a currently valid permission snapshot and, where configured, a PIN or second approver.
- Cached roles/permissions expire at their defined offline validity time; expiry fails closed for sensitive actions and can require reconnection/account recovery.
- A negative/revocation result takes precedence over a positive cached grant.
- New individual permissions and newly assigned sensitive roles are not assumed offline unless explicitly included in a signed snapshot and within validity.
- Payment recording, bill creation, stock consumption and shift functions may remain available to already-authorised active staff after normal network loss.
- Offline price changes, permission changes, account unlocks, audit exports and self-created approvals remain unavailable unless separately approved.

Emergency account revocation:

- When connected, management can publish a signed revocation record and set the account/session state inactive.
- On reconnection, the local POS downloads the revocation before allowing the account to resume sensitive work.
- An offline terminal cannot immediately verify a new cloud revocation without connectivity. It can only quarantine a device/account using a pre-delivered signed revocation or after reconnection.
- A device that misses the revocation is blocked from new sensitive writes after reconnection until its permission snapshot refreshes and a conflict/recovery check completes.
- Reconnection behaviour reauthenticates employees, refreshes signed permissions, closes stale sessions and records the refresh/recovery audit event.

This is a technical proposal. The exact offline validity period, emergency revocation mechanism and reconnect grace period require owner approval.

#### Offline permission/action matrix

| Action | Valid signed snapshot | Snapshot expired | Reconnection required |
|---|---|---|---|
| Login as an existing provisioned employee | Allowed when account is locally active and snapshot is valid | Existing active session may be allowed to lock/close only; new login is fail closed | Yes for credential recovery or account-status refresh |
| Enter/modify/cancel a bill within normal POS permissions | Allowed | Block new operation; existing UI can lock without closing shift | Yes to refresh then resume |
| Record cash or M-Pesa payment | Allowed for the cached payment permission | Block new payment | Yes to refresh, reauthenticate and verify duplicate references |
| Confirm served/consumed item | Allowed only for a currently cached `stock.consume.confirm` permission | Block confirmation | Yes to refresh permission and recheck stock |
| Record stock delivery or ordinary stock movement | Allowed only for cached delivery/movement permission | Block new movement | Yes to refresh and reconcile |
| Stock adjustment, wastage or payment correction | Requires cached approval and PIN/second approver where configured | Block; never create a stock deduction or correction | Yes before sensitive approval refresh |
| Complimentary approval | Requires cached approver permission and limit snapshot | Block | Yes to refresh limits and approver status |
| Price or catalogue change | Blocked as sensitive configuration offline | Block | Yes |
| Employee role, individual permission or account unlock change | Blocked offline | Block | Yes |
| Audit history, reports or exports | Allowed only for locally cached read permission and an approved export policy | Block sensitive export/read actions | Yes to refresh permissions and cloud audit data |
| Revoke account/session | May apply a pre-delivered signed revocation immediately | No cloud verification available | Yes to publish and confirm cloud revocation |

The matrix is intentionally fail closed for unknown or expired permissions. It may be narrowed after owner approval, but must not make sensitive writes available merely because the device cannot reach the cloud.

### 7.3 Roles and permissions

Use permission codes plus effective role and individual assignment:

- `shift.open`, `shift.close`
- `bill.create`, `bill.modify`, `bill.cancel`
- `payment.record`, `payment.correct`
- `stock.delivery`, `stock.adjust`, `stock.count`, `stock.waste`
- `price.change`
- `complimentary.approve`
- `expense.record`, `expense.approve`
- `report.view`, `report.export`
- `audit.view`
- `user.manage`, `permission.manage`

Temporary and shift-specific role assignments must evaluate against effective time and shift.

### 7.4 Approval architecture

Sensitive actions require server-side approval checks and a PIN or separate approver account. An approval record contains:

- Domain action and target.
- Requester.
- Approver.
- Required/obtained approval count.
- Outcome, timestamp and reason.
- Corresponding permission and limit snapshot.

The approval implementation must remain flexible enough for self/other-manager complimentary approval, stock adjustment policy, expense thresholds and optional two-person approval.

## 8. Offline testing strategy

### 8.1 Unit tests

Unit tests should cover:

- Full and mixed payment balance calculations.
- M-Pesa duplicate detection.
- Bill price snapshots.
- Stock deduction and return eligibility.
- WAC and COGS calculations.
- Keg serving volumes and variance.
- Handover and cash reconciliation calculations.
- Handover not counted as sales revenue.
- Permission and approval decisions.
- Audit payload generation.

### 8.2 Integration tests

Integration tests should cover database constraints and multi-record transactions:

- Bill creation with item history and stock movement.
- Payment settlement with components and M-Pesa uniqueness.
- Concurrent duplicate settlement attempts.
- Delivery, WAC and stock movement.
- Wastage/adjustment approval before stock deduction.
- Return restoration eligibility.
- Shift close with outstanding bills.
- Attendance corrections.
- Outbox creation in the same transaction as the source mutation.
- Cloud replay of the same event ID.
- Stock reservation, consumed deduction and duplicate deduction attempt.
- Unconsumed cancellation without stock movement; eligible returned item restoration.
- Combined-bill settlement with allocation to each source bill.
- Cash overpayment and mixed settlement with exact tendered/applied/change totals.
- Tip separation from sales, cash and M-Pesa reconciliation.
- Immutability trigger rejection for completed payment, movement and audit records.

### 8.3 Offline acceptance tests

- Create and add items to bills with the network disconnected.
- Restart the POS application locally and verify transactions remain.
- Record exact, overpaid and mixed payments offline.
- Reject a duplicate M-Pesa code offline.
- Open and close shifts offline.
- Record stock movements and print receipts offline.
- Restore connectivity and verify successful sync.
- Retry events during network loss and timeout.
- Simulate mid-batch sync interruption.
- Simulate duplicate event delivery.
- Simulate conflicting stock, payment or catalogue data.
- Verify conflict display and no silent overwrite.
- Verify original actor and event time survive sync.

### 8.4 Security and recovery tests

- Verify unauthorised endpoints cannot execute sensitive actions.
- Verify password/PIN lock and unlock behaviour.
- Verify screen lock while preserving active shift state.
- Verify audit and exports require permission.
- Restore a known local/cloud backup to an isolated environment.
- Reconcile transactions created after a backup point.
- Verify encrypted backup access and failed-backup notification.

No production deployment may proceed until the SRS acceptance criteria and the first-release acceptance scope pass.

## 9. Deployment and runtime boundaries

The proposed runtime has two deployment tiers:

- **Local POS tier:** Windows touchscreen, local application/database, printer, UPS and local network. It can operate independently of internet.
- **Cloud tier:** remote Django/API and PostgreSQL service for management access, central data and backups.

The exact database engine for local persistence, local service packaging and cloud hosting remain approval decisions. The design must not assume a naive database copy or master-master replication.

### 9.1 Backup requirements

The SRS backup requirements are mandatory requirements, not optional technical proposals:

- hourly backups;
- backups every six hours;
- daily backups;
- encrypted off-device/cloud storage;
- configurable retention periods for each backup frequency;
- successful and failed backup records;
- management notification for backup failures;
- controlled restoration into an isolated or approved recovery environment;
- audited restoration actions;
- periodic recovery testing.

Retention duration and recovery point/recovery time objectives remain open decisions and must not be invented in implementation.

Deployments require:

- Separate development/test/production settings.
- Protected environment-based secrets.
- TLS for remote communication.
- Device certificates or a similarly strong device identity mechanism.
- Database network restriction.
- Local encrypted storage and encrypted off-device backups.
- Health, sync-lag and disk-space monitoring.
- Reviewed migration and rollback/recovery procedures.

## 10. Requirements traceability

| Status | Meaning in this document |
|---|---|
| SRS-stated requirement | Directly stated in the SRS; remains subject to approval because the SRS is a Requirements Draft |
| Owner-approved decision | A specific project-owner approval recorded in `DECISION_LOG.md` |
| Technical proposal | A recommended implementation approach that still requires approval |
| Open decision | A value or operating rule not yet established by the SRS or project owner |
| Deferred decision | A later-phase requirement or integration intentionally not finalized for the current implementation |

The following examples preserve the distinction:

| Topic | Classification | Traceability |
|---|---|---|
| Individual accounts and permissions | SRS-stated requirement | FR-AUTH-001 through FR-AUTH-007 |
| Full-bill settlement and no partial settlement | SRS-stated requirement | FR-PAY-002, FR-PAY-003 and Business Rule 5 |
| Duplicate M-Pesa codes | SRS-stated requirement | FR-PAY-009, FR-MPESA-003 |
| Offline POS operation | SRS-stated requirement | FR-OFF-001 through FR-OFF-007 |
| Hybrid local/cloud deployment | SRS-stated requirement | Section 2.3 and FR-OFF-004/007 |
| WAC inventory valuation | SRS-stated requirement | FR-FIN-002 and FR-STOCK-010 |
| Python/Django, PostgreSQL, modular Django apps and template/static foundation | Owner-approved Phase 1 decision | `DECISION_LOG.md`, 2026-12-14 |
| Bootstrap/HTMX, PWA delivery, local/cloud runtime and synchronization | Technical proposal/open decision | No approval recorded |
| Transactional outbox | Technical proposal | Existing architecture recommendation; not itself an SRS implementation choice |
| Cloud/local authority matrix | Technical proposal | Proposed values require approval |
| Stock reservation/consumed deduction timing | Technical proposal/open decision | SRS does not state the exact consumed/cancelled transition |
| PostgreSQL local Windows service | Technical proposal/open decision | SRS requires local persistence but not the database engine |
| PostgreSQL immutability triggers | Technical proposal | Needed to implement the SRS no-silent-delete and audit requirements |
| Stock, payment and correction fields | Technical proposal | They implement explicit SRS concepts and must be approved if they change operational records |
| Hourly, six-hourly and daily backup frequencies | SRS-stated requirement | FR-BACK-001 |
| Backup retention duration and RPO/RTO | Open decision | SRS requires configurable retention but does not specify duration or targets |
| Tax rates and transaction-classification | Open decision | FR-FIN-007 requires validation |
| Product catalogue and prices | Open decision | SRS intentionally leaves exact values open |
| Final permission matrix | Open decision | FR-AUTH-003 requires management configuration |
| Two-person approval policy | Open decision | SRS permits management approval policy but not a final rule |
| Bootstrap/HTMX/PWA and remaining deployment/synchronization details | Technical proposal/open decision | No approval recorded |
| Automatic M-Pesa API and eTIMS | Deferred decision | SRS defers both from the initial release |

No technical proposal in this document is to be treated as an approved SRS change.

## 11. Technical risks

| Risk | Consequence | Proposed control |
|---|---|---|
| Local/cloud authority remains undefined | Inconsistent offline and remote changes | Approved conflict and authority policy before Phase 2 |
| Naive database replication | Duplicate bills, payments or stock movements | Stable UUIDs, outbox and idempotent receiver |
| Multiple devices assume the same M-Pesa code | Duplicate settlement | PostgreSQL uniqueness and receiver validation |
| Monetary calculations use floating point | Reconciliation and reporting errors | Decimal fields and integer minor units where suitable |
| Uncontrolled cross-module writes | Broken invariants and hidden data changes | Service-layer orchestration and database transactions |
| Permission changes during outage | Unauthorized or disallowed actions | Cached permission policy plus expiry and offline review policy |
| Backup restored over newer data | Lost or duplicated transactions | Isolated restore and reconciliation; no blind overwrite |
| Printer/SMS failure | Receipt status misinterpreted as transaction failure | Transaction success independent of receipt delivery |
| Clock drift | Incorrect event and conflict ordering | Use logical sequence and server ingestion metadata; keep actor-entered event time |
| Long-lived session/PIN compromise | Unauthorized approvals | Locking, PIN hashing, least privilege and audit |
| Premature implementation of later modules | Scope pressure and rework | Complete Phase 2 acceptance before Phase 3 |
| Stock reservation timing is misunderstood | Stock may be deducted too early or cancelled stock may be lost | Implement only after approval of the reservation/consumed transition |
| Local PostgreSQL is treated as a database-copy job | Corrupt live backups or inconsistent sync | Use PostgreSQL backup tools and encrypted, tested restore |
| Audit tables remain mutable by a compromised runtime role | Financial history can be silently altered | Use least privilege and database deny/triggers plus append-only roles |

## 12. Open decisions requiring approval

### 12.1 Architecture decisions

1. Approve Bootstrap/HTMX/PWA as UI choices if needed; Python/Django, PostgreSQL and modular Django template/static foundation are approved only for Phase 1.
2. Approve the modular-monolith deployment model.
3. Approve local PostgreSQL/runtime strategy for the Windows POS.
4. Approve the local/cloud authority model for each record category.
5. Approve the cloud transport, sync protocol and payload schema approach.
6. Approve the detailed conflict policy and manual-resolution workflow.
7. Approve device provisioning and trust mechanism.
8. Approve whether catalogue and permission changes may occur offline.
9. Approve the stock reservation, served/consumed and cancellation/deduction timing.
10. Approve the local Windows PostgreSQL service design and backup/restore tooling.
11. Approve the combined-bill settlement model and source-bill allocation history.
12. Approve the tendered/applied/change/tip accounting fields.
13. Approve the database-level audit and record immutability policy.
14. Approve the authority matrix for record categories during connectivity and outage.
15. Approve the stock physical/reserved/available model and abandoned-bill reservation expiry.
16. Approve who may confirm served/consumed items and the offline permission-cache validity period.
17. Approve the M-Pesa rule for combined settlements, including when a code may cover only one source bill.
18. Approve the WAC/COGS accounting treatment for complimentary, wastage and eligible returns.
19. Approve M-Pesa overpayment handling and any authorised refund or exception workflow.
20. Approve accounting validation for complimentary cost, wastage cost and gross-profit presentation.

### 12.2 Data and operation decisions

21. Approve the final employee permission matrix and role defaults.
22. Approve whether two employees can approve stock counts/adjustments and in what combinations.
23. Approve expense approval limits and optional two-manager approval.
24. Approve complimentary count/value limits and self-approval rules.
25. Approve the exact product catalogue, serving sizes and prices.
26. Approve tax categories, rates and inclusive/exclusive pricing.
27. Approve opening-stock and daily-count operating policy.
28. Approve business-day grouping and midnight shift handling.
29. Approve backup retention duration, RPO and RTO; hourly, six-hourly and daily frequencies remain SRS requirements.
30. Approve supplier payment and invoice matching rules.

### 12.3 Infrastructure decisions

31. Approve the existing touchscreen computer or replacement hardware.
32. Approve thermal printer model and width.
33. Approve cash drawer hardware if required.
34. Approve UPS and safe-shutdown requirements.
35. Approve cloud hosting and remote access provider.
36. Approve SMS and notification providers.
37. Approve the future M-Pesa integration product.
38. Approve Kenyan legal, privacy and records-retention requirements.

## 13. Proposed implementation sequence

1. Implement the approved Phase 1 Django/PostgreSQL foundation, settings and test tooling.
2. Obtain approval for the remaining design decisions relevant to each subsequent module.
3. Implement identity, devices, employees and effective permissions.
4. Implement shifts and attendance.
5. Implement catalogue, historical prices and basic stock records.
6. Implement bills, order items and immutable item history.
7. Implement payments, full/mixed settlement and M-Pesa uniqueness.
8. Implement local outbox, retry and idempotent cloud receive.
9. Implement cash float, handovers and reconciliation.
10. Implement basic stock deduction and audit history.
11. Implement receipts and printer/SMS adapters.
12. Implement offline acceptance tests and recovery procedures.
13. Implement initial reports and management acceptance workflows.
14. Begin Phase 3 inventory and keg modules only after Phase 2 acceptance.

