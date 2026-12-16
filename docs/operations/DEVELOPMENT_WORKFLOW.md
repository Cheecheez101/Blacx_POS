# Development Workflow for Copilot and Contributors

## 1. Before starting a task

1. Read `.github/copilot-instructions.md` (or the repository's actual Copilot instruction file).
2. Read `docs/PROJECT_OVERVIEW.md`, `docs/DECISION_LOG.md` and this status file.
3. Read the relevant SRS sections and architecture documents.
4. Inspect the current code, tests and migrations before proposing edits.
5. Identify dependencies and affected modules.

## 1.1 Phase 1 development setup (Windows PowerShell)

1. Create/activate the repository virtual environment if needed:

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install the pinned backend dependencies:

   ```powershell
   python -m pip install -r backend\requirements.txt
   ```

3. Copy `.env.example` to repository-root `.env`. `.env.example` is documentation only
   and is not loaded by Django. Set the blank database, role and password fields to the
   values confirmed by the authorized database administrator; their presence in `.env`
   does not verify that those PostgreSQL objects exist. Generate a fresh
   `DJANGO_SECRET_KEY` with
   `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`,
   and configure `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`
   and `POSTGRES_PORT` with the authorized administrator's existing database/role
   details. Have the administrator verify the database, role, grants and password
   authentication. Do not reset a password or create/drop a database without explicit
   authorization.

   For local development, keep actual values in the ignored repository-root `.env` and
   restrict access to that file and the repository directory. For managed deployments,
   inject environment variables through the approved secret-management mechanism.
   Never paste passwords into commands, logs or source control. The current process
   environment takes precedence over `.env`; remove stale variables if the intended `.env`
   values are not being used. Production settings do not load `.env`.

   Django requires a non-empty `DJANGO_SECRET_KEY`, `POSTGRES_DB`, `POSTGRES_USER` and
   `POSTGRES_PASSWORD` in development. It defaults the PostgreSQL host/port to
   `127.0.0.1:5432` if those values are omitted.

4. Start the server and verify the database-backed health endpoint:

   ```powershell
   python backend\manage.py runserver 127.0.0.1:8000
   Invoke-RestMethod http://127.0.0.1:8000/health/
   ```

   A healthy PostgreSQL connection returns `status=ok` and `database=ok`; database
   connection failures return HTTP 503. Do not describe PostgreSQL as configured until
   this endpoint or an equivalent `SELECT 1` has succeeded against PostgreSQL. To test
   the application-configured connection directly without printing credentials:

   ```powershell
   python backend\manage.py shell -c "from django.db import connection; cursor = connection.cursor(); cursor.execute('SELECT 1'); print(cursor.fetchone()); cursor.close()"
   ```

5. Run the isolated SQLite tests:

   ```powershell
   python backend\manage.py test tests.unit --settings=config.settings.test
   python backend\manage.py test tests.unit.test_health --settings=config.settings.test
   ```

   PostgreSQL tests use the separate `POSTGRES_TEST_USER` and
   `POSTGRES_TEST_PASSWORD` credentials; the test settings reject the runtime and
   migration roles. For an ephemeral create-and-cleanup run, an authorized DBA must
   confirm the configured test database name does not already exist, provision the
   test-only role, and temporarily grant it `CREATEDB`. Use a fresh name such as
   `blacx_pos_test_ephemeral`, inject the test role credentials from the approved
   secret manager, and run without `--keepdb`:

   ```powershell
   python backend\manage.py test tests.unit --settings=config.settings.test_postgresql
   ```

   Django creates and drops only that test database. Verify its removal, then have
   the DBA revoke the temporary `CREATEDB` grant. Never grant `CREATEDB` to
   `blacx_pos_app` or `blacx_pos_migration`, and never point tests at `POSTGRES_DB`.
   The exact SQL, verification and persistent `--keepdb` alternative are in
   `PHASE2_DATABASE_AND_OWNER_BOOTSTRAP.md`. SQLite tests remain isolated from
   PostgreSQL.

Production uses `config.settings.production`, requires environment variables for the
secret key, allowed hosts and PostgreSQL connection, and does not load `.env`. Keep
`DJANGO_DEBUG` disabled and use HTTPS in production.

Phase 2 database provisioning, migration-role separation, least-privilege runtime
grants, verification and one-time Owner bootstrap are documented in
`PHASE2_DATABASE_AND_OWNER_BOOTSTRAP.md`. Do not apply those migrations or create the
Owner account until the authorized DBA has reviewed and completed the documented setup.
Run reviewed migrations with `config.settings.migration`, which uses the distinct
`POSTGRES_MIGRATION_USER` and `POSTGRES_MIGRATION_PASSWORD`; do not change the
runtime role credentials to perform schema changes.

## 2. Task execution

For each task:
1. State what exists today.
2. State the exact scope and affected files/modules.
3. Identify business rules and permissions involved.
4. Identify data model/migration implications.
5. Implement the smallest coherent change.
6. Add or update automated tests.
7. Run relevant tests, linters and checks that are configured in the repository.
8. Review the diff for unrelated edits, secrets, destructive changes and regressions.
9. Update documentation and `DEVELOPMENT_STATUS.md` with verified results.

## 3. Copilot guardrails

- Do not generate the whole application in one request.
- Do not rewrite working modules just to match a preferred style.
- Do not invent requirements or silently resolve open decisions.
- Do not create migrations until the model design has been reviewed.
- Do not remove or squash migration history without explicit approval.
- Do not use real credentials in code or example files.
- Do not claim tests pass unless they were run and the output was checked.
- If a request conflicts with the SRS or a recorded approved decision, explain the conflict and ask for direction.
- When unsure, inspect documentation and code first.

## 4. Definition of done

A task is complete only when:
- The requested behaviour is implemented.
- Applicable business rules and permissions are enforced server-side.
- Data integrity and audit requirements are met.
- Automated tests cover normal, invalid and important edge cases.
- Relevant tests have actually been run.
- Migrations are reviewed and safe.
- Documentation and status are updated.
- Remaining limitations are clearly reported.

## 5. Suggested task prompt

> Continue the existing BLACX POS repository. Read the Copilot instructions, project overview, SRS sections, decision log and relevant architecture docs. Inspect the current implementation before editing. Implement only [specific task]. Preserve existing behaviour and migrations. First provide a concise plan and list affected files; then make the changes, add tests, run them and report exact results. Do not invent business rules or silently change architecture.
