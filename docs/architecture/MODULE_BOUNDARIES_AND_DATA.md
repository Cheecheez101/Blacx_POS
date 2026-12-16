# Module Boundaries and Data Responsibilities

This document describes proposed ownership boundaries based on the SRS data requirements. It is not a final database schema. Define actual models, constraints and relationships in the approved technical design before migrations are created.

## 1. Module responsibilities

| Module | Main responsibility | Key records / concepts |
|---|---|---|
| Core | Shared settings, identifiers, common utilities | Business settings, configuration |
| Accounts | Authentication and access control | User account, role, permission, PIN/security events |
| Employees | Staff profile and employment status | Employee |
| Shifts | Shift lifecycle and assigned staff | Shift, shift assignment, bartender |
| Attendance | Clock-in/out and corrections | Attendance record, correction |
| Catalog | Products, categories and selling options | Category, product, serving option, price |
| Sales | Orders and customer bills | Customer descriptor, bill, bill item, item history |
| Payments | Payment recording and validation | Payment, payment component, M-Pesa reference |
| Cash management | Float, handovers and reconciliation | Cash movement, handover, cash count, reconciliation |
| Inventory | Stock ledger, counts and adjustments | Stock item/balance, movement, count, adjustment |
| Kegs | Keg lifecycle and volume accounting | Keg, opening/closing readings, serving deduction, variance |
| Suppliers | Supplier and purchase records | Supplier, delivery, invoice, supplier balance |
| Expenses | Business expenses | Expense, receipt attachment |
| Approvals | Controlled approval workflows | Approval request, decision, approver |
| Audit | Immutable-style activity history | Audit event, actor, timestamp, reason, before/after values |
| Reports | Read-only reporting and aggregation | Report queries/snapshots as required |
| Notifications | Configurable alerts | Notification, delivery attempt |
| Receipts | Receipt rendering and output | Receipt record, print attempt |
| Sync | Local/cloud change exchange | Outbox item, sync cursor, sync attempt, conflict |
| Integrations | External provider adapters | Provider configuration and external references |

## 2. Important data invariants

- Each staff account must identify one employee; shared staff credentials are not allowed.
- Role assignment can vary by shift; do not assume a permanent role is the only operational role.
- A bill must retain its responsible waiter and original shift context even when it remains unpaid after shift closure.
- A bill's order-item history must preserve changes and cancellations.
- A bill can have separate payment components, including cash and M-Pesa, but must not be partially settled under the current business rule.
- An M-Pesa transaction reference must be unique for settlement use.
- Cash handovers must identify both the employee handing over and the bartender receiving it.
- Internal handovers must not be counted as fresh business receipts.
- Complimentary transactions must be distinguishable from paid sales.
- Stock movements must preserve their reason and source transaction.
- Stock adjustments and wastage approvals must identify the requesting and approving actors.
- Supplier invoices may have multiple payment records.
- Tips must be separately represented from pub revenue.
- Historical records and audit history must not be silently overwritten.

## 3. Financial and inventory conventions

- Use decimal fields and explicit currency precision for money; never use binary floating-point for financial calculations.
- Record payment components individually.
- Purchases increase inventory; COGS is recognised as stock is sold.
- Inventory valuation uses weighted average cost (WAC).
- Keep known keg wastage separate from unexplained keg variance.
- Preserve source transactions for reversals and corrections; do not erase the original event.

## 4. Schema design guidance

Before adding a model:
1. Check whether an equivalent model already exists.
2. Identify the owning module.
3. Identify relationships and deletion/retention behaviour.
4. Define uniqueness and check constraints.
5. Define transaction boundaries for multi-record updates.
6. Define audit requirements.
7. Define offline ID and synchronisation behaviour.
8. Add migrations and tests.

Do not implement a final schema based only on this conceptual document. Review the SRS, approved technical design and existing migrations.
