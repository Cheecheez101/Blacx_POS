# BLACX POS — Decision Log

This file records decisions and their status. Update it when the project owner explicitly approves, rejects or changes a decision. Do not convert a proposal into an approved decision without confirmation.

## Status definitions

- **SRS-stated requirement:** Written in SRS 1.0 but the document is `Requirements Draft`; it remains pending final SRS approval.
- **Proposed:** Recommended during planning but not yet explicitly approved.
- **Open:** Requires a decision or validation.
- **Deferred:** Intentionally planned for a later phase.

Project authorization, the specific expense requirements below, and the Phase 1 technical foundation are owner-approved. Decisions about UI frameworks, local/cloud topology, deployment, sync and remaining architecture details stay open unless separately recorded.

## SRS-stated requirements from SRS v1.0 (Requirements Draft)

| Area | Requirement |
|---|---|
| Initial POS | One active bartender terminal |
| Users | Individual employee accounts; no shared accounts |
| Roles | Employees may rotate between waiter/bartender duties by shift |
| Order entry | Bartender enters orders in initial configuration |
| Stock location | One initial location at the bar |
| Bills | Open bills carry across shifts with original history and waiter responsibility |
| Settlement | Full settlement only; no partial settlement |
| Payments | Cash and manually verified M-Pesa initially |
| M-Pesa references | A transaction reference must not settle multiple bills |
| Mixed payment | Cash and M-Pesa components can be recorded against one bill |
| Tips | Staff tips are excluded from business sales revenue |
| Complimentary items | Authorised, stock-deducted and excluded from collected sales revenue |
| Costing | Weighted average cost |
| Keg reporting | Known wastage and unexplained variance remain distinct |
| Offline | Local POS functions continue during internet outage |
| Sync | Synchronisation must prevent duplicate records |
| Management | Secure remote access when internet is available |
| Audit | Significant actions/corrections preserve traceability |
| Hardware | Initial target is a Windows-based touchscreen; inspect existing equipment |
| Deployment | Hybrid local/cloud requirement |

## Technology choices and approval status

| Decision | Current proposal | Status |
|---|---|---|
| Backend | Python + Django | Approved for Phase 1 foundation |
| Database | PostgreSQL | Approved for Phase 1 foundation; local runtime and cloud topology remain open |
| Template/static foundation | Django templates and configured static assets | Approved for Phase 1 foundation |
| UI framework | Bootstrap + HTMX | Proposed |
| POS delivery | Browser-based responsive app/PWA | Proposed |
| Architecture | Modular Django application structure | Approved for Phase 1 foundation |
| Local/cloud runtime and synchronisation | Local-first runtime with controlled cloud synchronisation | Proposed implementation approach; hybrid requirement is confirmed, detailed topology remains open |
| Packaging/deployment | To be selected after hardware and hosting review | Open |

## Open decisions from the SRS

- Exact product catalogue, serving options and selling prices.
- Exact touchscreen hardware and whether it includes a computer.
- Thermal printer model and cash drawer hardware.
- Development and operating budget.
- Cloud hosting provider and detailed local/cloud topology.
- SMS and notification providers.
- M-Pesa product and future integration provider.
- Applicable tax rates, classifications and tax-inclusive/exclusive configuration.
- Kenyan legal, privacy and records-retention review.
- Backup retention periods and recovery time/recovery point targets.
- Expense approval thresholds.
- Notification recipients and alert severity.
- Whether selected manager actions require two-person approval.
- Final employee permission matrix.
- Final development schedule and phase acceptance dates.
- Business-day grouping where shifts cross midnight.
- Discount, promotion and happy-hour rules.
- Stock reservation and deducted-on-consumed timing.
- Local/cloud write authority and conflict resolution for catalogue, prices, permissions, bills, payments, inventory and corrections.
- Combined-bill settlement allocation and source-bill history.
- Tendered/applied/change/tip accounting fields.
- Local Windows PostgreSQL runtime, backup and recovery tooling.
- Database-level append-only and update/delete protection for completed financial and audit records.
- Physical/reserved/available stock quantities, reservation expiry and abandoned-bill handling.
- Offline permission cache validity, fail-closed actions and emergency revocation behaviour.
- Who may confirm served/consumed items and duplicate-consumption prevention.
- M-Pesa transaction-code handling inside combined-bill settlements.
- WAC/COGS treatment for sales, complimentary consumption, wastage and eligible returns.
- M-Pesa overpayment and authorised refund or exception workflow.
- Offline permission snapshot validity, revocation and reconnect grace period.
- Accounting validation for complimentary cost, wastage cost and gross-profit presentation.
- Backup retention duration and RPO/RTO; hourly, six-hourly and daily frequencies are SRS-stated requirements.
- Whether staff tips may exist without an associated bill/payment, and whether physical cash tips may be temporarily held in the shared drawer and how that custody is recorded and paid out.

## Change record

Add newest decisions at the top using this format:

### 2026-12-11 — Decision title
- **Status:** Approved / 
- **Decision:** Exact decision.
- **Reason:** Why it was made.
- **Affected areas:** Modules, data, workflows or deployment affected.
- **Migration/compatibility impact:** State impact or `None`.
- **Approved by:** Project owner / authorised approver.

Never invent an approval date or approver.

### 2026-12-14 — Project authorised to proceed
- **Status:** Approved
- **Decision:** Proceed with BLACX POS using the existing SRS and reviewed technical design as the project scope, together with additional owner-approved requirements. The SRS remains `Requirements Draft`; this authorization does not approve proposed technologies, architecture details, or other open decisions.
- **Reason:** The project owners have given the official go-ahead for implementation.
- **Affected areas:** Project delivery and implementation sequencing.
- **Migration/compatibility impact:** None.
- **Approved by:** Project owners.

### 2026-12-14 — Expense management requirements
- **Status:** Approved
- **Decision:** Expense management must support maintenance expenses recording particular/description, date, labour cost and total cost (including examples such as sink repairs); recurring expenses including water, sewage, soap, tissues and other configured recurring expenses; and miscellaneous expenses including Karao Police, Kanjoo and Authority. Expense categories must be reflected in financial reports.
- **Reason:** Additional requirements expressly requested and approved by the project owners.
- **Affected areas:** Expenses and financial reports.
- **Migration/compatibility impact:** None at this documentation stage; determine schema and migration impacts during module design.
- **Approved by:** Project owners.

### 2026-12-14 — Phase 1 project foundation
- **Status:** Approved
- **Decision:** Establish the project foundation using Python and Django with PostgreSQL, environment-based settings, separate development and production configuration, modular Django applications, database health checking, Django templates/static configuration, logging and automated tests. This approval is limited to the foundation phase and does not resolve local/cloud deployment, sync, UI framework, or other open architecture decisions.
- **Reason:** Explicit owner direction in the Phase 1 implementation task.
- **Affected areas:** Backend foundation, settings, database connectivity, health checks and tests.
- **Migration/compatibility impact:** No business models or migrations are approved or required for this foundation.
- **Approved by:** Project owner.
