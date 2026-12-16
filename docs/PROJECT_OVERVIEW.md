# BLACX POS — Project Overview

**Source of truth:** `BLACKX SOFTWARE REQUIREMENTS SPECIFICATION.docx` (SRS v1.0, Requirements Draft)  
**Project:** BLACX Point-of-Sale and Business Management System  
**Location:** Kenya  
**Target first release in SRS:** January 2027  
**Initial operation:** One active bartender POS terminal  
**Deployment requirement:** Hybrid local and cloud architecture

## 1. Purpose

BLACX POS is a purpose-built POS and business-management platform for a pub in Kenya. It is intended to replace manual order recording, paper billing, cash handover records, stock tracking and financial reconciliation with a controlled digital system.

The system must improve operational and financial control, employee accountability, payment verification, inventory visibility, reporting and management oversight. It must remain usable during internet interruptions.

## 2. Business environment and users

- Approximately 3–4 waiters on a typical day.
- Approximately one bartender per shift.
- One active POS terminal at the bar initially.
- Managers access management functions and reports, including remotely.
- Employees may rotate between waiter and bartender duties on different shifts.
- Each employee has an individual account; roles are assigned according to responsibilities for the relevant shift.
- One initial stock location: the bar.

### Bartender
Operates the POS, opens/closes shifts, enters waiter and counter orders, manages bills and payments, verifies manually reported M-Pesa payments, receives waiter cash handovers and performs other authorised operational tasks.

### Waiter
Takes and serves orders, communicates orders to the bartender, may collect cash and hand it to the bartender, provides information for M-Pesa verification, and remains associated with the customers/bills they serve. Waiters do not directly enter orders into the POS in the initial configuration.

### Manager
Oversees sales, payments, staff, products, stock, suppliers, expenses, approvals, reports, audit history and system configuration, subject to permissions.

### Authorised employee
May receive specific additional permissions from management, such as recording expenses or deliveries.

## 3. Scope

The system includes:
- POS orders, customer bills and outstanding bills.
- Cash and M-Pesa payment recording and reconciliation.
- Employee accounts, permissions, shifts and attendance.
- Cash handovers and shift reconciliation.
- Product catalogue, serving options and prices.
- Bottled-drink, spirit and keg inventory.
- Stock deliveries, physical counts, adjustments, wastage, breakage and returns.
- Supplier records, invoices, payments and balances.
- Complimentary drinks and approvals.
- Expenses and financial management.
- Reports, dashboards, receipts and notifications.
- Offline operation, cloud synchronisation, backup, recovery and audit history.
- Tax calculations, with applicable Kenyan tax configuration requiring validation.

## 4. Critical business rules

1. Every employee uses an individual account; no shared staff accounts.
2. Only the assigned bartender operates initial POS order entry.
3. Waiter accountability must remain attached to the bills/customers they serve.
4. Unpaid bills survive shift closure and retain their original shift and responsibility history.
5. Partial settlement is not supported: a customer settles the full outstanding bill.
6. One M-Pesa transaction reference cannot settle more than one bill.
7. Mixed cash and M-Pesa payments are supported and recorded as separate payment components.
8. Tips belong to staff and are excluded from business sales revenue.
9. Complimentary drinks require authorisation, deduct stock and are not collected sales revenue.
10. Purchases increase inventory; COGS is recognised when items are sold.
11. Inventory valuation uses weighted average cost (WAC).
12. Known keg wastage and unexplained keg variance are reported separately. Unexplained variance must not automatically be labelled theft or spillage.
13. Financial, stock, payment and audit records must not be silently deleted or overwritten.
14. Corrections and approvals must retain actor, timestamp, reason and relevant old/new values.
15. Waiter-to-bartender cash handovers are internal transfers, not new business cash inflows.

## 5. Operating requirements

- Local POS operation must continue without internet for order entry, bills, cash payments, manual M-Pesa recording, shifts, stock movements and printing.
- Local transactions must be retained safely and synchronised when connectivity returns.
- Managers require secure remote access when connectivity is available.
- Backups must be encrypted, off-device, monitored and restorable.
- The POS interface must be touchscreen-friendly and management interfaces must support modern mobile and desktop browsers.
- The initial target is a Windows-based touchscreen computer; exact hardware must be inspected before final deployment decisions.

## 6. Initial release and later phases

The SRS prioritises a first usable release with accounts, roles, shifts, attendance, catalogue/prices, orders, bills, payments, basic stock deduction, receipts, basic reports, cash reconciliation, audit and local offline operation.

Later phases add deeper inventory and keg management, supplier workflows, physical counts, wastage/returns, costing, advanced financial reports, approvals, remote dashboards, notifications and exports.

The SRS identifies these as out of scope for the initial release or later integration work: automatic Safaricom M-Pesa API integration, KRA eTIMS integration, WhatsApp/email digital receipts, multiple simultaneously active bartender terminals, multiple stock locations, electronic cash drawer integration, advanced loyalty/promotions, customer deposits and automated supplier integrations.

## 7. Technology status

Python/Django, PostgreSQL, and the modular Django/template/static foundation are approved for Phase 1 as recorded in `DECISION_LOG.md`. Bootstrap, HTMX, PWA delivery, local/cloud topology and deployment details remain proposals or open decisions; the SRS itself does not mandate these technologies.

## 8. Source-of-truth order

When making a change:
1. Follow the latest explicitly approved project-owner decision.
2. Follow the SRS for business requirements.
3. Follow the approved technical design and architecture documents for implementation details.
4. Follow the current code and migrations when preserving existing implementation.
5. Treat unapproved ideas as proposals, not requirements.

If sources conflict, stop and explain the conflict rather than silently choosing one.
