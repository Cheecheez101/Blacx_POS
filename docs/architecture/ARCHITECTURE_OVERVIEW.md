# Architecture Overview

## 1. Purpose and constraints

BLACX POS is required to operate as a hybrid local/cloud system. The bar's POS must continue core operations during internet outages, while management needs secure remote access and cloud backups when connectivity is available.

The initial deployment has one active bartender terminal and one stock location. The design should permit future additional POS terminals, employees and stock locations without requiring a full rewrite.

## 2. Proposed logical layers

The following is a proposed logical separation, not a claim that these components have already been implemented:

1. **User interface:** Touchscreen POS interface and responsive management interface.
2. **Application/business layer:** Authentication, permissions, orders, bills, payments, shifts, inventory, approvals and reporting.
3. **Local persistence:** Durable local records required for offline operation.
4. **Synchronisation layer:** Controlled transfer of eligible changes between local and cloud services.
5. **Cloud services:** Remote management access, central reporting/visibility and off-device backups.
6. **Integration adapters:** M-Pesa provider integration, SMS, receipt printer and future services.

## 3. Proposed code organisation

Use separate modules/apps for cohesive business capabilities. Suggested Django apps:

- `core`
- `accounts`
- `employees`
- `shifts`
- `attendance`
- `catalog`
- `sales`
- `payments`
- `cash_management`
- `inventory`
- `kegs`
- `suppliers`
- `expenses`
- `approvals`
- `audit`
- `reports`
- `notifications`
- `receipts`
- `sync`
- `integrations`

Keep business rules in service/domain functions rather than duplicating them in views, templates or API handlers. Views should validate requests, invoke application services and return responses.

## 4. Architecture principles

- Preserve business invariants at the application and database levels where possible.
- Use database transactions for financial and stock operations.
- Use decimal arithmetic for money and measured quantities where appropriate.
- Make important operations traceable and attributable to an individual.
- Avoid hardcoded product prices, serving sizes, tax rates and approval limits.
- Keep external services behind adapters so provider changes do not spread through core business logic.
- Keep the POS workflow simple and touchscreen-friendly.
- Keep management functions permission-controlled and usable on mobile and desktop browsers.
- Do not introduce microservices without a demonstrated need.

## 5. Local/cloud boundary

The SRS confirms hybrid local/cloud operation but does not fully prescribe the exact deployment topology, authority model or replication technology. Those details must be designed and approved before implementation.

At minimum, document:
- Which component is authoritative for each type of record.
- How remote managers see locally created transactions during an outage.
- How concurrent changes are handled.
- How IDs are generated without network access.
- How deletion/voiding is represented without erasing history.
- How sync retries, failures and monitoring work.
- How local devices are securely provisioned and recovered.

## 6. Security boundaries

- Authenticate each staff member individually.
- Enforce role and permission checks on the server, not only in the UI.
- Protect management and approval actions.
- Hash passwords and PINs using appropriate password-hashing mechanisms.
- Encrypt network communication.
- Keep secrets out of source control.
- Restrict access to audit and financial records.
- Log privileged actions and export activity where required.

## 7. Decisions still required

Refer to `../DECISION_LOG.md`. Python/Django, PostgreSQL and the modular template/static project foundation are approved for Phase 1. The UI framework, local/cloud topology, hosting, local runtime installation model, authentication for remote managers and hardware integration details remain to be confirmed.
