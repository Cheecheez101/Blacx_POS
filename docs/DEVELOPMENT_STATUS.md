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
- PostgreSQL connectivity: Django connects to `blacx_pos` as non-superuser `blacx_pos_app`; Phase 2 migrations were applied to `public` by that role. Least-privilege schema ownership remediation is still pending DBA action.

## Implementation status

Use only these statuses: `Not started`, `In progress`, `Implemented`, `Tested`, `Accepted`, `Blocked`.

| Module / capability | Status | Notes / evidence |
|---|---|---|
| Project implementation | In progress | Official project authorization and Phase 1 foundation decisions recorded 2026-12-14. |
| Repository and Django foundation | Tested | Development settings connect to `blacx_pos` as non-superuser `blacx_pos_app`; `/health/` returned HTTP 200 after migrations. Runtime schema ownership still needs DBA remediation. |
| Authentication and permissions | In progress | Custom account, login/logout, password change, idle session expiry, lockout, audit events, group permissions and tested one-time bootstrap command. Migrations are applied in `public`; runtime ownership remediation and real Owner bootstrap are pending. |
| Employee management | In progress | Employee create/update/deactivation, actor timestamps and permission-controlled system access roles pass isolated tests. Migrations are applied in `public`; schema/ownership remediation remains pending. |
| PostgreSQL application schema | Blocked | All migrations are applied, but 11 tables and 10 sequences in `public` are owned by runtime role `blacx_pos_app`. Although it lacks schema `CREATE`, ownership still permits schema changes and audit mutation. DBA runbook prepared at `operations/PHASE2_DATABASE_AND_OWNER_BOOTSTRAP.md`. |
| Initial Owner account | Blocked | No user or employee profile exists. CLI-only bootstrap command is implemented and tested in isolated databases; run only after DBA ownership transfer and runtime permission checks. |
| Shifts and attendance | Not started | Flexible shifts; audited corrections |
| Product catalogue and pricing | Not started | Configurable products and serving options |
| Orders and customer bills | Not started | Open bills, changes and history |
| Payments | Not started | Cash, manual M-Pesa, mixed payment and duplicate reference prevention |
| Cash handovers and reconciliation | Not started | Handover is internal transfer |
| Basic inventory deduction | Not started | Initial release requirement |
| Receipts and printing | Not started | Printer model still open |
| Basic sales reports | Not started | Initial release requirement |
| Audit trail | Not started | Required for significant actions |
| Offline local operation | Not started | Must be verified without internet |
| Cloud synchronisation | Not started | Architecture and conflict rules must be designed and tested |
| Keg management | Not started | Later phase |
| Suppliers and deliveries | Not started | Later phase |
| Stock counts and adjustments | Not started | Later phase |
| Wastage and returns | Not started | Later phase |
| Expenses and supplier payments | Not started | Later phase |
| Financial reports / WAC / P&L | Not started | Later phase |
| Management dashboard and notifications | Not started | Later phase |
| External integrations | Not started | M-Pesa API and eTIMS deferred |

## Current task

- **Task:** Prepare a dedicated migration role and resolve PostgreSQL test-database creation safely.
- **Date:** 2026-12-16.
- **Modules/files:** Added `backend/config/settings/migration.py` for separate migration credentials and updated `backend/config/settings/test_postgresql.py` to require credentials for a distinct test-only role. Updated `.env.example`, `docs/operations/DEVELOPMENT_WORKFLOW.md`, this status file and `docs/operations/PHASE2_DATABASE_AND_OWNER_BOOTSTRAP.md`. No schema migration was added.
- **Dependencies:** No new dependencies.
- **Migrations:** The user applied all migrations in the development database. `showmigrations --plan` confirms contenttypes, auth, accounts (including `0002_user_must_change_password`), employees and sessions are applied; `migrate --check` reports no pending migrations. App migrations create tables; `accounts.0002` adds a boolean defaulting to `false`. No destructive migration operation was found, and no data/database reset was performed.
- **Tests/checks:** Before separating test credentials, the 20-test suites passed on SQLite and PostgreSQL using `blacx_pos_test` with `--keepdb`. The user reports PostgreSQL test setup without `--keepdb` fails with `permission denied to create database`. `blacx_pos_app` does not have `CREATEDB`; test settings now require separate `blacx_pos_test_runner` credentials. Migration-settings and PostgreSQL-test-settings Django checks pass without connecting; development `check` and migration-drift checks also pass. PostgreSQL tests have not yet been rerun with the dedicated test role or a fresh database.
- **Manual verification:** The configured runtime role is `blacx_pos_app`, current schema is `public`; `USAGE=true`, schema `CREATE=false`, database `CREATE=false`, and `rolsuper`/`rolcreatedb`/`rolcreaterole=false`. It still owns 11 application tables and 10 sequences and can update/delete audit rows due to ownership. The existing `blacx_pos_test` database is owned by `blacx_pos_app`. Neither `blacx_pos_migration` nor `blacx_pos_test_runner` exists. The `Owner` group has `employees.manage_employee_permissions`; there are zero users, employee profiles and audit events. No PostgreSQL role, schema, grant or database was changed.
- **Awaiting authorized DBA:** Review and apply the dedicated-schema/ownership procedure and migration role SQL in `operations/PHASE2_DATABASE_AND_OWNER_BOOTSTRAP.md`, preserving current database objects and migration history. Configure the migration command with `config.settings.migration`; keep the migration password separate from runtime credentials. The procedure also defines a temporary `CREATEDB` grant for the separate test-only role, with explicit revocation after Django creates and removes a fresh ephemeral test database. Do not grant `CREATEDB` or `public` schema `CREATE` to `blacx_pos_app`.
- **PostgreSQL test verification pending:** After DBA authorization and role provisioning, run the full 20-test suite against a fresh, confirmed-unused ephemeral test database, verify Django destroys it, and revoke the test role's temporary `CREATEDB`. Then rerun Django checks, migration-drift checks and the health endpoint. Do not use or drop the existing `blacx_pos_test` or production database as part of the ephemeral run.
- **Awaiting Owner bootstrap:** No Owner account/profile has been created. The CLI-only command is implemented and passed isolated tests; do not run until DBA remediation and runtime permission verification pass. It records an operator reference, creates a non-superuser Owner/profile, rejects duplicate bootstrap and requires password change at first login.
- **Known audit limitation:** Python model guards alone do not prevent bulk ORM or direct SQL mutation. The prepared database grants restrict audit events to insert/select only, but those grants are not yet applied on `blacx_pos`; current table ownership leaves audit updates/deletes possible.
- **Role boundary:** Owner, Manager, Bartender and Waiter are system access groups in this phase. Bartender/Waiter operational duties must be assigned per shift when shifts are implemented; no permanent operational assignment is created here.
- **Branch:** `main`.
- **Last verified commit:** `c7b3e96` (initial project commit; current implementation remains uncommitted).
- **Known open decisions:** Hardware, hosting and detailed sync architecture decisions remain open.

## Implementation roadmap

1. **Foundation and identity:** Complete DBA schema provisioning, apply migrations, bootstrap Owner and final PostgreSQL verification before starting shifts and attendance.
2. **Core POS:** Implement catalogue and prices, sales/orders, bills, payments, cash management and receipts.
3. **Initial operational release:** Implement basic inventory deduction, audit, approvals, reports and offline local operation; verify critical acceptance rules.
4. **Extended management:** Implement deeper inventory/keg workflows, suppliers and deliveries, expenses (including approved expense categories), detailed financial reporting, notifications and dashboards.
5. **Cloud synchronization and production readiness:** Implement approved sync/conflict policies, backup/recovery, deployment and deferred integrations; complete offline, security and recovery acceptance.

The phase sequence preserves the requested priority. Do not begin Phase 3 until Phase 2 migrations, Owner bootstrap and final PostgreSQL verification are successful.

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
