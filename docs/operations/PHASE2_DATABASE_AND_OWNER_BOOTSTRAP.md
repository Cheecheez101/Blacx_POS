# Phase 2 Database Migration and Initial Owner Runbook

## Status and scope

This procedure records the current post-migration state and the DBA remediation still
required. The project owner ran `python backend\manage.py migrate --noinput`; all
migrations are now applied in schema `public`. No privileged remediation SQL or Owner
bootstrap has been run by the development agent.

The database owner is `postgres`, the `public` schema owner is `pg_database_owner`,
and no `blacx_pos` schema, `blacx_pos_migration` role or
`blacx_pos_test_runner` role currently exists. The runtime
role is not a superuser and cannot create databases or roles. It currently has
`USAGE`, but not schema `CREATE`, on `public`. However, it owns all 11 migrated tables
and their sequences, so it can still alter/drop them and update/delete audit events.
This ownership is not acceptable for the final runtime role. The Owner, Employee and
account-audit tables contain zero rows; Django role, permission and migration records
are present and must be preserved.

The prior temporary `CREATE` grant on `public` is no longer effective:
`has_schema_privilege('blacx_pos_app', 'public', 'CREATE')` returns false. The
existing `blacx_pos_test` database is owned by `blacx_pos_app`; it is not the
ephemeral database name prescribed below and must not be dropped or recreated as part
of that procedure.

The Phase 2 migrations are additive:

- `accounts.0001_initial`: creates the custom user and account-audit tables.
- `accounts.0002_user_must_change_password`: adds a non-null boolean with default
  `false`.
- `employees.0001_initial`: creates employee profiles and their protected user links.

They contain no table drops, field removals, data rewrites or irreversible data
migrations. `employees.0001_initial` depends on the configured swappable user model.
`showmigrations --plan` now reports all migrations applied. The schema move below must
preserve the existing `django_migrations` rows; do not reset or fake migrations.

## DBA remediation: isolate schema and transfer ownership

The migration command was run as `blacx_pos_app` against the default `public` schema.
That role owns every resulting table and sequence. A runtime role that owns the audit
table can update/delete it regardless of ordinary table grants, and can alter/drop all
objects it owns. The currently observed `public` schema `CREATE` privilege is false,
but that does not remove the object-owner powers. Do not bootstrap Owner until this
ownership issue is corrected and verified.

Use the existing `blacx_pos_app` only at runtime. Create a separate
`blacx_pos_migration` role, which is not a superuser and has no `CREATEDB` or
`CREATEROLE` privilege. It owns a dedicated `blacx_pos` schema and all migrated
objects. PostgreSQL's `ALTER TABLE ... SET SCHEMA` moves rows, indexes, constraints
and sequences owned by table columns; this preserves data and migration records.
Django uses the current PostgreSQL `search_path`, so a database-scoped role setting
selects the dedicated schema. Runtime credentials stay unchanged; migrations use the
separate `config.settings.migration` profile. See the [PostgreSQL `ALTER TABLE`
documentation](https://www.postgresql.org/docs/current/sql-altertable.html).

Before any DDL, the DBA must take and verify an appropriate backup, stop application
processes, and recheck the roles, schema names and object list. Do not drop, recreate,
reset or fake migrations. If the role/schema already exists, inspect and reconcile it
instead of rerunning `CREATE`.

### 1. Create the migration identity and dedicated schema

Run as an authorized database administrator. Set the migration role password
interactively with `\password`; do not include it in SQL or a command line.

```sql
CREATE ROLE blacx_pos_migration
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
GRANT CONNECT ON DATABASE blacx_pos TO blacx_pos_migration;

CREATE SCHEMA blacx_pos AUTHORIZATION blacx_pos_migration;
GRANT USAGE ON SCHEMA blacx_pos TO blacx_pos_app;

ALTER DEFAULT PRIVILEGES FOR ROLE blacx_pos_migration IN SCHEMA blacx_pos
    GRANT SELECT ON TABLES TO blacx_pos_app;
ALTER DEFAULT PRIVILEGES FOR ROLE blacx_pos_migration IN SCHEMA blacx_pos
    GRANT USAGE, SELECT ON SEQUENCES TO blacx_pos_app;
```

In `psql`, set the secret with `\password blacx_pos_migration`. Store and inject it
only through the approved secret manager. Do not expose credentials in a document,
command line, log or source control.

### 2. Move the existing Phase 2 objects without dropping data

Run the following transaction as a PostgreSQL administrator authorized to alter these
objects. The current migration history and seeded auth/permission rows are moved with
the tables and must remain intact.

```sql
BEGIN;

ALTER TABLE public.accounts_accountauditevent SET SCHEMA blacx_pos;
ALTER TABLE public.accounts_user SET SCHEMA blacx_pos;
ALTER TABLE public.accounts_user_groups SET SCHEMA blacx_pos;
ALTER TABLE public.accounts_user_user_permissions SET SCHEMA blacx_pos;
ALTER TABLE public.auth_group SET SCHEMA blacx_pos;
ALTER TABLE public.auth_group_permissions SET SCHEMA blacx_pos;
ALTER TABLE public.auth_permission SET SCHEMA blacx_pos;
ALTER TABLE public.django_content_type SET SCHEMA blacx_pos;
ALTER TABLE public.django_migrations SET SCHEMA blacx_pos;
ALTER TABLE public.django_session SET SCHEMA blacx_pos;
ALTER TABLE public.employees_employee SET SCHEMA blacx_pos;

ALTER TABLE blacx_pos.accounts_accountauditevent OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.accounts_user OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.accounts_user_groups OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.accounts_user_user_permissions OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.auth_group OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.auth_group_permissions OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.auth_permission OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.django_content_type OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.django_migrations OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.django_session OWNER TO blacx_pos_migration;
ALTER TABLE blacx_pos.employees_employee OWNER TO blacx_pos_migration;

ALTER SEQUENCE blacx_pos.accounts_accountauditevent_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.accounts_user_groups_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.accounts_user_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.accounts_user_user_permissions_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.auth_group_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.auth_group_permissions_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.auth_permission_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.django_content_type_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.django_migrations_id_seq OWNER TO blacx_pos_migration;
ALTER SEQUENCE blacx_pos.employees_employee_id_seq OWNER TO blacx_pos_migration;

REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA blacx_pos FROM blacx_pos_app;
REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA blacx_pos FROM blacx_pos_app;
GRANT SELECT ON ALL TABLES IN SCHEMA blacx_pos TO blacx_pos_app;
GRANT INSERT, UPDATE
    ON TABLE blacx_pos.accounts_user, blacx_pos.employees_employee
    TO blacx_pos_app;
GRANT INSERT ON TABLE blacx_pos.accounts_accountauditevent TO blacx_pos_app;
GRANT INSERT, DELETE ON TABLE blacx_pos.accounts_user_groups TO blacx_pos_app;
GRANT INSERT, UPDATE, DELETE ON TABLE blacx_pos.django_session TO blacx_pos_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA blacx_pos TO blacx_pos_app;

COMMIT;
```

After the transaction commits, set role-specific paths for new connections:

```sql
ALTER ROLE blacx_pos_migration IN DATABASE blacx_pos
    SET search_path = blacx_pos;
ALTER ROLE blacx_pos_app IN DATABASE blacx_pos
    SET search_path = blacx_pos;
```

These are Phase 2 runtime permissions only. `accounts_user_groups` needs insert/delete
for role changes; `django_session` needs insert/update/delete for normal session
rotation and logout. Audit events receive insert/select only. The runtime role must
not own tables, sequences or the schema. Review and add narrowly scoped grants for
each later module before deploying its migrations; do not grant blanket DML or DDL
rights to the runtime role.

There are no temporary privileges in this procedure. The migration identity retains
schema ownership so future migrations can run; it must not be used by the web process.

Verify the runtime role has `USAGE` but not `CREATE` on schema `blacx_pos`, has no
database `CREATE`, `CREATEDB` or superuser privilege, and resolves
`current_schema()` to `blacx_pos`. Verify the migration role is not a superuser and
cannot create databases or roles.

Run these read-only checks while connected as the runtime role:

```sql
SELECT current_user, current_schema(),
       has_schema_privilege(current_user, current_schema(), 'USAGE') AS schema_usage,
       has_schema_privilege(current_user, current_schema(), 'CREATE') AS schema_create,
       has_database_privilege(current_user, current_database(), 'CREATE') AS database_create;

SELECT rolname, rolsuper, rolcreatedb, rolcreaterole
FROM pg_roles
WHERE rolname IN ('blacx_pos_app', 'blacx_pos_migration');

SELECT has_table_privilege(
           current_user,
           'blacx_pos.accounts_accountauditevent',
           'UPDATE'
       ) AS audit_update,
       has_table_privilege(
           current_user,
           'blacx_pos.accounts_accountauditevent',
           'DELETE'
       ) AS audit_delete;

SELECT tablename
FROM pg_tables
WHERE schemaname = 'blacx_pos'
ORDER BY tablename;
```

For `blacx_pos_app`, expect `schema_usage=true`, `schema_create=false`,
`database_create=false`, `rolsuper=false`, `rolcreatedb=false`, and both audit
mutation checks false. This database-level protection complements the audit model's
instance-level `save()`/`delete()` guards; those Python guards alone do not prevent
bulk ORM or direct SQL changes. The migration/schema owner remains a trusted privileged
identity.

No temporary grant to the runtime role is part of this procedure. If a separate
temporary grant is approved instead, document its exact scope and expiration before
execution, use only a migration identity, and revoke it immediately after migrations.
Do not grant `CREATE` on shared `public` to `blacx_pos_app`.

## Migration execution and post-remediation verification

The project owner has already applied all listed migrations in `public`. Do not
re-apply them before the DBA has moved the existing migration records and tables into
`blacx_pos`. After the DBA transaction and role `search_path` changes, `showmigrations`
must still report every migration as applied. The following is the command for
reviewed migrations after that transfer and for future schema changes.

Use `config.settings.migration`, which reads the separate
`POSTGRES_MIGRATION_USER` and `POSTGRES_MIGRATION_PASSWORD` settings. It does not
require or use the runtime `POSTGRES_USER`/`POSTGRES_PASSWORD` credentials. Supply the
migration password from the approved secret manager in the process environment; do
not type or echo it. Non-secret connection settings may come from the repository `.env`.

```powershell
$env:POSTGRES_MIGRATION_USER = "blacx_pos_migration"
# Inject POSTGRES_MIGRATION_PASSWORD from the approved secret manager.
try {
    python backend\manage.py showmigrations --plan --settings=config.settings.migration
    if ($LASTEXITCODE -ne 0) { throw "Could not read migration status." }

    python backend\manage.py migrate --noinput --settings=config.settings.migration
    if ($LASTEXITCODE -ne 0) { throw "Migration command failed." }

    python backend\manage.py migrate --check --settings=config.settings.migration
    if ($LASTEXITCODE -ne 0) { throw "Unapplied migrations remain." }
}
finally {
    Remove-Item Env:POSTGRES_MIGRATION_USER -ErrorAction SilentlyContinue
    Remove-Item Env:POSTGRES_MIGRATION_PASSWORD -ErrorAction SilentlyContinue
}
```

Run only after the DBA has reviewed the SQL, moved the existing tables and verified
the migration role. It must target `blacx_pos`, never the test database. Do not drop,
recreate, reset or fake migrations.

Afterward, run checks from a fresh process with the normal `.env` runtime credentials:

```powershell
python backend\manage.py showmigrations --plan --settings=config.settings.development
python backend\manage.py migrate --check --settings=config.settings.development
python backend\manage.py check --database default --settings=config.settings.development
python backend\manage.py runserver 127.0.0.1:8000
Invoke-RestMethod http://127.0.0.1:8000/health/
```

Confirm all expected tables exist in schema `blacx_pos`, including
`django_migrations`, `django_content_type`, `auth_group`, `auth_permission`,
`accounts_user`, `accounts_accountauditevent`, `employees_employee` and
`django_session`, and no Phase 2 tables remain in `public`. Confirm all tables and
sequences are owned by `blacx_pos_migration`, and `showmigrations` marks all migrations
applied. Run the required runtime insert/update/group/session operations in a single
transaction and roll it back; confirm the probe account is absent afterward. Verify
`has_schema_privilege('blacx_pos_app', 'blacx_pos', 'CREATE')` is false, the app role
owns no tables or sequences, and it cannot update or delete
`accounts_accountauditevent`. Do not report database setup as complete until these
checks have actually run.

The owner group and its `manage_employee_permissions` permission were seeded by
`post_migrate`. The application has no user or employee profile yet. A transactionally
rolled-back runtime probe verified account/employee writes, group reassignment, audit
insert and session create/delete with the current credentials; it left no probe rows.
Those writes currently succeed because the runtime role owns the tables. Repeat the
probe after the DBA ownership transfer to validate the narrower grants.

## Isolated PostgreSQL test database

The current PostgreSQL test settings previously inherited the runtime role. The
observed `blacx_pos_app` has no `CREATEDB` (and `public` schema `CREATE` is false),
while the existing `blacx_pos_test` database is owned by `blacx_pos_app`. Django's
normal PostgreSQL test runner creates a test database unless `--keepdb` is used;
that `CREATE DATABASE` fails without `CREATEDB`. The application database and
`blacx_pos_test` must not be dropped or recreated as part of this procedure.

The test settings now require the separate `POSTGRES_TEST_USER` and
`POSTGRES_TEST_PASSWORD` credentials; they reject using the runtime or migration
role. The test connection uses the non-production maintenance database
`POSTGRES_TEST_MAINTENANCE_DB` (default `postgres`) before database setup; the test
database name must differ from both it and `POSTGRES_DB`. Use a test-only login,
`blacx_pos_test_runner`, with no membership in either application role and no
privileges on the `blacx_pos` schema or its tables. For a test run that creates and
cleans up its own database, an authorized DBA should first confirm
`blacx_pos_test_ephemeral` does not already exist. Then provision the test-only role
and grant `CREATEDB` only for the test window:

```sql
-- Connected to postgres. Expect zero rows before the test run.
SELECT datname
FROM pg_database
WHERE datname = 'blacx_pos_test_ephemeral';

CREATE ROLE blacx_pos_test_runner
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
GRANT CONNECT ON DATABASE postgres TO blacx_pos_test_runner;
```

In `psql`, set the test-only password with `\password blacx_pos_test_runner`. Store
and inject it using the approved secret manager. Immediately before the test run,
the DBA temporarily grants:

```sql
ALTER ROLE blacx_pos_test_runner CREATEDB;
```

Set `POSTGRES_TEST_DB=blacx_pos_test_ephemeral` and inject
`POSTGRES_TEST_USER=blacx_pos_test_runner` plus `POSTGRES_TEST_PASSWORD` into a
dedicated PowerShell process. Run without `--keepdb` so Django creates and then drops
only that fresh test database:

```powershell
$env:POSTGRES_TEST_DB = "blacx_pos_test_ephemeral"
$env:POSTGRES_TEST_USER = "blacx_pos_test_runner"
# Inject POSTGRES_TEST_PASSWORD from the approved secret manager.
try {
    python backend\manage.py test tests.unit --settings=config.settings.test_postgresql
    if ($LASTEXITCODE -ne 0) { throw "PostgreSQL tests failed." }
}
finally {
    Remove-Item Env:POSTGRES_TEST_DB -ErrorAction SilentlyContinue
    Remove-Item Env:POSTGRES_TEST_USER -ErrorAction SilentlyContinue
    Remove-Item Env:POSTGRES_TEST_PASSWORD -ErrorAction SilentlyContinue
}
```

After the command exits, verify the test runner reported database destruction and a
DBA confirms `blacx_pos_test_ephemeral` is absent from `pg_database`. Then immediately
revoke the temporary privilege and maintenance-database connection grant:

```sql
-- Connected to postgres. Expect zero rows.
SELECT datname
FROM pg_database
WHERE datname = 'blacx_pos_test_ephemeral';

ALTER ROLE blacx_pos_test_runner NOCREATEDB;
REVOKE CONNECT ON DATABASE postgres FROM blacx_pos_test_runner;

SELECT rolname, rolsuper, rolcreatedb, rolcreaterole
FROM pg_roles
WHERE rolname = 'blacx_pos_test_runner';
```

As the DBA, also verify the test role has no effective `USAGE` on schema
`blacx_pos` and no `SELECT` privilege on `blacx_pos.accounts_user`. Do not grant it
access to `blacx_pos`; the test settings use `postgres` only as the maintenance
connection, then switch to the ephemeral test database.

Run the following as a DBA connected to `blacx_pos`; both privilege values should be
false:

```sql
SELECT has_schema_privilege(
           'blacx_pos_test_runner', 'blacx_pos', 'USAGE'
       ) AS app_schema_usage,
       has_table_privilege(
           'blacx_pos_test_runner', 'blacx_pos.accounts_user', 'SELECT'
       ) AS app_user_select;
```

If the test process exits abnormally or the ephemeral database remains, do not drop
it automatically; have the DBA inspect it and authorize any cleanup. The permanent
test role has no `CREATEDB`. Do not grant `CREATEDB` to `blacx_pos_app` or
`blacx_pos_migration`. For routine repeat runs, a DBA may instead pre-create a
dedicated test database owned by the test-only role and use `--keepdb`; that route
needs no `CREATEDB`, but intentionally retains the test database and must not be
confused with the create-and-cleanup procedure above.

## One-time initial Owner bootstrap

The management command is intentionally CLI-only; there is no public Owner
registration endpoint. Do not run it until the DBA ownership transfer and
runtime-permission checks above have passed and this procedure has been reviewed.

Run using the runtime role, not the migration role or a superuser:

```powershell
python backend\manage.py bootstrap_owner --settings=config.settings.development
```

The command prompts for an authorized operator reference, Owner username, full name,
optional contact details, and the initial password twice through a non-echoing secure
prompt. It refuses to run without an interactive terminal so password entry cannot
fall back to echoed input. Django password validators run before creation. Passwords
are never printed or written to the audit metadata. The transaction creates a
non-staff, non-superuser account, Employee profile, Owner group assignment and
`owner.bootstrapped` audit event.

The command checks for an existing Owner before prompting, then takes a
transaction-scoped PostgreSQL advisory lock and rechecks before writing. This
serializes concurrent bootstrap attempts without requiring `UPDATE` on `auth_group`.
It aborts if the role or its `manage_employee_permissions` permission is missing.
`must_change_password` is set at creation; middleware restricts the account to password
change or logout until the Owner changes the initial password. The successful password
change is audited and clears the requirement.

Because there is no pre-existing authenticated application user during first
bootstrap, the audit event has a null actor FK and records the operator reference,
bootstrap command and target account in metadata. Keep the change/ticket reference
non-secret and retain the audit row.

Do not use `createsuperuser`: it grants Django superuser/staff access and bypasses the
intended Owner group permission boundary.

## Current completion gate

- DBA schema/ownership remediation: **awaiting authorized DBA**; migrations currently reside in `public` and are owned by `blacx_pos_app`.
- Application migrations on `blacx_pos`: **applied**, but in the wrong schema/ownership boundary for least-privilege runtime.
- PostgreSQL runtime connectivity, reads, and rollback-probed writes: **verified**; DDL/audit mutation privileges still fail the least-privilege gate due table ownership.
- Dedicated migration role: **not provisioned**; use `blacx_pos_migration` and `config.settings.migration` after DBA review.
- PostgreSQL test DB creation/cleanup: **awaiting authorized test-role setup**; current `blacx_pos_test` is owned by `blacx_pos_app`, which lacks `CREATEDB`. The public-schema `CREATE` grant is currently revoked. The separate `blacx_pos_test_runner` procedure uses a temporary `CREATEDB` grant and a new ephemeral DB; it has not been run.
- Initial Owner account/profile: **not created; awaiting DBA remediation and final runtime permission verification**.
- Phase 3: **not started**.
