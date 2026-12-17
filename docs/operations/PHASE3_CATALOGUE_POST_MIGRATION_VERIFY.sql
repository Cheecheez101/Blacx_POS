-- BLACX POS catalogue post-migration verification.
-- READ-ONLY. Run only after explicit production migration authorization and
-- successful catalogue migrations catalog.0001_initial and
-- catalog.0002_sellingpricehistory_catalog_price_option_effective_uniq.
-- An authorized DBA must first confirm the connection is to database
-- blacx_pos. This script does not connect, migrate, or change data.

-- 1. Confirm connection context.
SELECT current_database() AS connected_database,
       current_user AS executing_role,
       current_database() = 'blacx_pos' AS database_name_matches;

-- Verify runtime schema/database boundaries remain restricted after migration.
SELECT n.nspname AS schema_name,
       pg_catalog.pg_get_userbyid(n.nspowner) AS schema_owner,
       app.oid IS NOT NULL AS app_role_exists,
       CASE WHEN n.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(app.oid, n.oid, 'USAGE')
       END AS app_schema_usage,
       CASE WHEN n.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(app.oid, n.oid, 'CREATE')
       END AS app_schema_create,
       CASE WHEN d.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_database_privilege(app.oid, d.oid, 'CREATE')
       END AS app_database_create
FROM pg_catalog.pg_namespace n
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
LEFT JOIN pg_catalog.pg_database d ON d.datname = 'blacx_pos'
WHERE n.nspname = 'blacx_pos';

-- 2. Verify all four expected catalogue tables and their owners. Missing
-- objects remain visible rather than causing later privilege checks to fail.
WITH expected_tables(object_name) AS (
    VALUES
        ('catalog_productcategory'),
        ('catalog_product'),
        ('catalog_productsellingoption'),
        ('catalog_sellingpricehistory')
)
SELECT e.object_name,
       c.oid IS NOT NULL AS exists_in_schema,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN c.relowner = migration_role.oid
       END AS owned_by_migration_role,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL THEN
            pg_catalog.has_table_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL THEN
            pg_catalog.has_table_privilege(app.oid, c.oid, 'INSERT')
       END AS app_insert,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL THEN
            pg_catalog.has_table_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL THEN
            pg_catalog.has_table_privilege(app.oid, c.oid, 'DELETE')
       END AS app_delete,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL THEN
            pg_catalog.has_table_privilege(app.oid, c.oid, 'TRUNCATE')
       END AS app_truncate
FROM expected_tables e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND c.relkind IN ('r', 'p')
LEFT JOIN pg_catalog.pg_roles migration_role
       ON migration_role.rolname = 'blacx_pos_migration'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.object_name;

-- Required runtime rights: SELECT on all four tables; INSERT and UPDATE on
-- category, product and selling option; INSERT only on price history.
-- DELETE and TRUNCATE must be false for every catalogue table. Price history
-- UPDATE must also be false.

-- 3. Verify all four expected catalogue sequences and runtime privileges.
WITH expected_sequences(object_name) AS (
    VALUES
        ('catalog_productcategory_id_seq'),
        ('catalog_product_id_seq'),
        ('catalog_productsellingoption_id_seq'),
        ('catalog_sellingpricehistory_id_seq')
)
SELECT e.object_name,
       c.oid IS NOT NULL AS exists_in_schema,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN c.relowner = migration_role.oid
       END AS owned_by_migration_role,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'USAGE')
       END AS app_usage,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update
FROM expected_sequences e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND c.relkind = 'S'
LEFT JOIN pg_catalog.pg_roles migration_role
       ON migration_role.rolname = 'blacx_pos_migration'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.object_name;

-- Expected: migration ownership and app USAGE/SELECT for each sequence.

-- 4. Verify audit table and sequence privileges. These objects predate the
-- catalogue migrations and must retain their existing audit capabilities.
SELECT c.relname AS audit_table,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'INSERT')
       END AS app_insert,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'DELETE')
       END AS app_delete,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'TRUNCATE')
       END AS app_truncate
FROM pg_catalog.pg_namespace n
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = 'accounts_accountauditevent'
      AND c.relkind IN ('r', 'p')
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
WHERE n.nspname = 'blacx_pos';

SELECT c.relname AS audit_sequence,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'USAGE')
       END AS app_usage,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update
FROM pg_catalog.pg_namespace n
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = 'accounts_accountauditevent_id_seq'
      AND c.relkind = 'S'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
WHERE n.nspname = 'blacx_pos';

-- Required audit rights: table SELECT/INSERT and sequence USAGE/SELECT;
-- UPDATE, DELETE and TRUNCATE on the audit table must remain false.

-- 5. Verify the existing account, employee, auth and session table grants.
-- All privilege functions below operate only on actual catalogued tables.
WITH expected_tables(object_name) AS (
    VALUES
        ('accounts_accountauditevent'),
        ('accounts_user'),
        ('accounts_user_groups'),
        ('accounts_user_user_permissions'),
        ('auth_group'),
        ('auth_group_permissions'),
        ('auth_permission'),
        ('django_content_type'),
        ('django_migrations'),
        ('django_session'),
        ('employees_employee')
)
SELECT e.object_name AS table_name,
       c.oid IS NOT NULL AS exists_in_schema,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'INSERT')
       END AS app_insert,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'DELETE')
       END AS app_delete,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'TRUNCATE')
       END AS app_truncate
FROM expected_tables e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND c.relkind IN ('r', 'p')
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.object_name;

-- Expected existing grants per the Phase 2 runtime proposal: SELECT on
-- existing tables; accounts_user and employees_employee additionally INSERT
-- and UPDATE; accounts_user_groups additionally INSERT and DELETE;
-- django_session additionally INSERT, UPDATE and DELETE; audit additionally
-- INSERT but not UPDATE/DELETE. Review the actual output against the recorded
-- preflight report; these expectations are not proof that grants exist.

-- 6. Verify preserved account and inventory sequences, when those sequences
-- actually exist. Missing inventory objects are reported as absent; no
-- privilege function is called for a missing sequence.
WITH expected_sequences(object_name, subsystem) AS (
    VALUES
        ('accounts_accountauditevent_id_seq', 'accounts'),
        ('accounts_user_groups_id_seq', 'accounts'),
        ('accounts_user_id_seq', 'accounts'),
        ('accounts_user_user_permissions_id_seq', 'accounts'),
        ('auth_group_id_seq', 'accounts'),
        ('auth_group_permissions_id_seq', 'accounts'),
        ('auth_permission_id_seq', 'accounts'),
        ('django_content_type_id_seq', 'accounts'),
        ('django_migrations_id_seq', 'accounts'),
        ('employees_employee_id_seq', 'employees'),
        ('inventory_stocklocation_id_seq', 'inventory'),
        ('inventory_stockitem_id_seq', 'inventory')
)
SELECT e.subsystem,
       e.object_name,
       c.oid IS NOT NULL AS exists_in_schema,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       app.oid IS NOT NULL AS app_role_exists,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'USAGE')
       END AS app_usage,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update
FROM expected_sequences e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND c.relkind = 'S'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.subsystem, e.object_name;

-- 7. Verify inventory table privileges only for inventory objects actually
-- present. Under the currently reported live state, inventory migrations have
-- not been applied, so the three tables may correctly be absent here.
WITH expected_tables(object_name) AS (
    VALUES
        ('inventory_stocklocation'),
        ('inventory_stockitem'),
        ('inventory_stockmovement')
)
SELECT e.object_name,
       c.oid IS NOT NULL AS exists_in_schema,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       app.oid IS NOT NULL AS app_role_exists,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'INSERT')
       END AS app_insert,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'DELETE')
       END AS app_delete,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'TRUNCATE')
       END AS app_truncate
FROM expected_tables e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND c.relkind IN ('r', 'p')
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.object_name;

-- Compare account and any existing inventory permission results with the
-- pre-migration DBA report. The catalogue migrations must not alter those
-- existing privileges or create inventory objects.

-- 8. Compare this Owner-account count with the value recorded by the current
-- state preflight. A mismatch requires investigation; the catalogue migrations
-- must not create or modify Owner accounts.
SELECT count(DISTINCT u.id) AS owner_account_count
FROM blacx_pos.accounts_user u
JOIN blacx_pos.accounts_user_groups ug ON ug.user_id = u.id
JOIN blacx_pos.auth_group g ON g.id = ug.group_id
WHERE g.name = 'Owner';

-- 9. Confirm both catalogue migration records are present in Django history.
WITH expected_migrations(name) AS (
    VALUES
        ('0001_initial'),
        ('0002_sellingpricehistory_catalog_price_option_effective_uniq')
)
SELECT 'catalog' AS app,
       e.name,
       m.applied,
       m.name IS NOT NULL AS migration_record_exists
FROM expected_migrations e
LEFT JOIN blacx_pos.django_migrations m
       ON m.app = 'catalog'
      AND m.name = e.name
ORDER BY e.name;

-- Expected: exactly two rows, one for each authorized catalogue migration.
