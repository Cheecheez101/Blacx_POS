-- BLACX POS catalogue current-state DBA preflight.
-- READ-ONLY: execute only after an authorized DBA confirms the connection is
-- to database blacx_pos. This script does not connect to a database.
-- Catalogue and inventory migrations are currently reported as unapplied.
-- This script checks actual objects; future objects are listed separately.

-- 1. Confirm connection context before interpreting any result.
SELECT current_database() AS connected_database,
       current_user AS executing_role,
       current_database() = 'blacx_pos' AS database_name_matches;

-- 2. Required role existence and attributes. Missing roles remain visible.
WITH expected_roles(role_name, expected_login) AS (
    VALUES
        ('blacx_pos_app', true),
        ('blacx_pos_migration', true),
        ('blacx_pos_test_runner', true)
)
SELECT e.role_name,
       e.expected_login,
       r.oid IS NOT NULL AS role_exists,
       r.rolcanlogin AS can_login,
       r.rolsuper AS is_superuser,
       r.rolcreatedb AS can_create_database,
       r.rolcreaterole AS can_create_roles,
       r.rolreplication AS can_replicate,
       r.rolinherit AS inherits_role_privileges,
       r.rolbypassrls AS bypasses_row_level_security,
       r.rolconnlimit AS connection_limit,
       r.rolvaliduntil AS login_valid_until
FROM expected_roles e
LEFT JOIN pg_catalog.pg_roles r ON r.rolname = e.role_name
ORDER BY e.role_name;

-- 3. Database owner and database-level privileges. Privilege checks are
-- guarded by successful role/database catalog lookups.
SELECT d.datname AS database_name,
       pg_catalog.pg_get_userbyid(d.datdba) AS database_owner,
       r.rolname AS checked_role,
       CASE WHEN d.oid IS NOT NULL AND r.oid IS NOT NULL
            THEN pg_catalog.has_database_privilege(r.oid, d.oid, 'CONNECT')
       END AS can_connect,
       CASE WHEN d.oid IS NOT NULL AND r.oid IS NOT NULL
            THEN pg_catalog.has_database_privilege(r.oid, d.oid, 'CREATE')
       END AS can_create_schema,
       CASE WHEN d.oid IS NOT NULL AND r.oid IS NOT NULL
            THEN pg_catalog.has_database_privilege(r.oid, d.oid, 'TEMP')
       END AS can_create_temp_objects
FROM pg_catalog.pg_database d
CROSS JOIN (
    VALUES
        ('blacx_pos_app'),
        ('blacx_pos_migration'),
        ('blacx_pos_test_runner')
) AS expected(role_name)
LEFT JOIN pg_catalog.pg_roles r ON r.rolname = expected.role_name
WHERE d.datname = 'blacx_pos'
ORDER BY r.rolname;

-- 4. Schema owner and role privileges. No schema is created by this script.
WITH expected_roles(role_name) AS (
    VALUES
        ('blacx_pos_app'),
        ('blacx_pos_migration'),
        ('blacx_pos_test_runner')
)
SELECT n.nspname AS schema_name,
       pg_catalog.pg_get_userbyid(n.nspowner) AS schema_owner,
       e.role_name AS checked_role,
       CASE WHEN n.oid IS NOT NULL AND r.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(r.oid, n.oid, 'USAGE')
       END AS can_use_schema,
       CASE WHEN n.oid IS NOT NULL AND r.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(r.oid, n.oid, 'CREATE')
       END AS can_create_schema_objects
FROM expected_roles e
LEFT JOIN pg_catalog.pg_roles r ON r.rolname = e.role_name
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
ORDER BY e.role_name;

-- 5. All actual tables in the application schema, ownership, and effective
-- runtime privileges. Privilege functions run only for catalogued tables.
SELECT n.nspname AS schema_name,
       c.relname AS table_name,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'INSERT')
       END AS app_insert,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'DELETE')
       END AS app_delete,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_table_privilege(app.oid, c.oid, 'TRUNCATE')
       END AS app_truncate
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
WHERE n.nspname = 'blacx_pos'
  AND c.relkind IN ('r', 'p')
ORDER BY c.relname;

-- 6. All actual sequences in the application schema, ownership, and effective
-- runtime privileges. Privilege functions run only for catalogued sequences.
SELECT n.nspname AS schema_name,
       c.relname AS sequence_name,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'USAGE')
       END AS app_usage,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'SELECT')
       END AS app_select,
       CASE WHEN app.oid IS NOT NULL
            THEN pg_catalog.has_sequence_privilege(app.oid, c.oid, 'UPDATE')
       END AS app_update
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
WHERE n.nspname = 'blacx_pos'
  AND c.relkind = 'S'
ORDER BY c.relname;

-- 7. Expected current account/auth/session tables and sequences. This reports
-- actual presence/ownership; it does not imply a privilege is granted.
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
SELECT e.object_name,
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

WITH expected_sequences(object_name) AS (
    VALUES
        ('accounts_accountauditevent_id_seq'),
        ('accounts_user_groups_id_seq'),
        ('accounts_user_id_seq'),
        ('accounts_user_user_permissions_id_seq'),
        ('auth_group_id_seq'),
        ('auth_group_permissions_id_seq'),
        ('auth_permission_id_seq'),
        ('django_content_type_id_seq'),
        ('django_migrations_id_seq'),
        ('employees_employee_id_seq')
)
SELECT e.object_name,
       c.oid IS NOT NULL AS exists_in_schema,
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
FROM expected_sequences e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND c.relkind = 'S'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.object_name;

-- 8. Expected catalogue and inventory objects are future objects in the
-- reported live state. This check is catalog-only and calls no privilege
-- functions. A present object is an unexpected state to investigate.
WITH expected_future_objects(object_name, object_kind, migration_group) AS (
    VALUES
        ('catalog_productcategory', 'table', 'catalogue'),
        ('catalog_product', 'table', 'catalogue'),
        ('catalog_productsellingoption', 'table', 'catalogue'),
        ('catalog_sellingpricehistory', 'table', 'catalogue'),
        ('catalog_productcategory_id_seq', 'sequence', 'catalogue'),
        ('catalog_product_id_seq', 'sequence', 'catalogue'),
        ('catalog_productsellingoption_id_seq', 'sequence', 'catalogue'),
        ('catalog_sellingpricehistory_id_seq', 'sequence', 'catalogue'),
        ('inventory_stocklocation', 'table', 'inventory'),
        ('inventory_stockitem', 'table', 'inventory'),
        ('inventory_stockmovement', 'table', 'inventory'),
        ('inventory_stocklocation_id_seq', 'sequence', 'inventory'),
        ('inventory_stockitem_id_seq', 'sequence', 'inventory')
)
SELECT e.migration_group,
       e.object_kind,
       e.object_name,
       c.oid IS NOT NULL AS currently_exists,
       pg_catalog.pg_get_userbyid(c.relowner) AS current_owner
FROM expected_future_objects e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.object_name
      AND CASE WHEN e.object_kind = 'sequence' THEN c.relkind = 'S'
               ELSE c.relkind IN ('r', 'p')
          END
ORDER BY e.migration_group, e.object_kind, e.object_name;

-- 9. Default ACLs set for objects created by blacx_pos_migration in this
-- schema. These are configuration records, not proof of privileges on current
-- objects. Compare the ACL text with the required SELECT/table and
-- USAGE+SELECT/sequence defaults in the operations runbook.
SELECT pg_catalog.pg_get_userbyid(d.defaclrole) AS creating_role,
       n.nspname AS schema_name,
       d.defaclobjtype AS object_type,
       d.defaclacl AS default_acl,
       CASE WHEN acl.grantee = 0 THEN 'PUBLIC'
            ELSE pg_catalog.pg_get_userbyid(acl.grantee)
       END AS grantee,
       acl.privilege_type,
       acl.is_grantable
FROM pg_catalog.pg_default_acl d
JOIN pg_catalog.pg_roles owner_role ON owner_role.oid = d.defaclrole
LEFT JOIN pg_catalog.pg_namespace n ON n.oid = d.defaclnamespace
LEFT JOIN LATERAL pg_catalog.aclexplode(d.defaclacl) acl ON true
WHERE owner_role.rolname = 'blacx_pos_migration'
  AND (d.defaclnamespace = 0 OR n.nspname = 'blacx_pos')
ORDER BY d.defaclobjtype, n.nspname, grantee, acl.privilege_type;

-- 10. Confirm that blacx_pos_app owns no current tables or sequences.
SELECT count(*) FILTER (WHERE c.relkind IN ('r', 'p')) AS app_owned_table_count,
       count(*) FILTER (WHERE c.relkind = 'S') AS app_owned_sequence_count
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
JOIN pg_catalog.pg_roles app ON app.oid = c.relowner
WHERE n.nspname = 'blacx_pos'
  AND app.rolname = 'blacx_pos_app'
  AND c.relkind IN ('r', 'p', 'S');

-- 11. Owner-account baseline for comparison with the post-migration check.
-- The account tables are known current objects; record this result in the
-- dated DBA preflight report before any authorized production migration.
SELECT count(DISTINCT u.id) AS owner_account_count
FROM blacx_pos.accounts_user u
JOIN blacx_pos.accounts_user_groups ug ON ug.user_id = u.id
JOIN blacx_pos.auth_group g ON g.id = ug.group_id
WHERE g.name = 'Owner';

-- The actual current state is whatever the catalog queries above return.
-- Expected catalogue and inventory objects or privileges are not represented
-- as verified until present and inspected after an authorized migration.
