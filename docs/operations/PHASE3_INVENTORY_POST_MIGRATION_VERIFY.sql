-- BLACX POS inventory post-migration verification.
-- READ-ONLY. Run only after explicit production migration authorization
-- and successful inventory migrations.
-- First confirm current_database() = 'blacx_pos'.

SELECT current_database() AS connected_database,
       current_user AS executing_role,
       current_database() = 'blacx_pos' AS database_name_matches;

-- 1. Verify schema isolation and role attributes.
SELECT n.nspname AS schema_name,
       pg_catalog.pg_get_userbyid(n.nspowner) AS schema_owner,
       app.oid IS NOT NULL AS app_role_exists,
       migration_role.oid IS NOT NULL AS migration_role_exists,
       test_role.oid IS NOT NULL AS test_runner_role_exists,
       CASE WHEN n.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(app.oid, n.oid, 'USAGE')
       END AS app_schema_usage,
       CASE WHEN n.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(app.oid, n.oid, 'CREATE')
       END AS app_schema_create,
       CASE WHEN n.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(migration_role.oid, n.oid, 'USAGE')
       END AS migration_schema_usage,
       CASE WHEN n.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN pg_catalog.has_schema_privilege(migration_role.oid, n.oid, 'CREATE')
       END AS migration_schema_create
FROM pg_catalog.pg_namespace n
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
LEFT JOIN pg_catalog.pg_roles migration_role ON migration_role.rolname = 'blacx_pos_migration'
LEFT JOIN pg_catalog.pg_roles test_role ON test_role.rolname = 'blacx_pos_test_runner'
WHERE n.nspname = 'blacx_pos';

-- 2. Verify inventory tables and migration ownership.
WITH expected_tables(table_name) AS (
    VALUES
        ('inventory_stocklocation'),
        ('inventory_stockitem'),
        ('inventory_stockmovement')
)
SELECT e.table_name,
       c.oid IS NOT NULL AS exists_in_schema,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN c.relowner = migration_role.oid
       END AS owned_by_migration_role,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN c.relowner = app.oid
       END AS owned_by_runtime_role,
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
      AND c.relname = e.table_name
      AND c.relkind IN ('r', 'p')
LEFT JOIN pg_catalog.pg_roles migration_role ON migration_role.rolname = 'blacx_pos_migration'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
ORDER BY e.table_name;

-- 3. Verify the append-only account audit event table and its sequence.
SELECT c.relname AS audit_table,
       pg_catalog.pg_get_userbyid(c.relowner) AS object_owner,
       CASE WHEN c.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN c.relowner = migration_role.oid
       END AS owned_by_migration_role,
       CASE WHEN c.oid IS NOT NULL AND app.oid IS NOT NULL
            THEN c.relowner = app.oid
       END AS owned_by_runtime_role,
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
LEFT JOIN pg_catalog.pg_roles migration_role
       ON migration_role.rolname = 'blacx_pos_migration'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
WHERE n.nspname = 'blacx_pos';

SELECT c.relname AS audit_sequence,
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
FROM pg_catalog.pg_namespace n
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = 'accounts_accountauditevent_id_seq'
      AND c.relkind = 'S'
LEFT JOIN pg_catalog.pg_roles migration_role
       ON migration_role.rolname = 'blacx_pos_migration'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
WHERE n.nspname = 'blacx_pos';

-- 4. Verify inventory sequences.
WITH expected_sequences(sequence_name) AS (
    VALUES
        ('inventory_stocklocation_id_seq'),
        ('inventory_stockitem_id_seq')
)
SELECT e.sequence_name,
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
       END AS app_update,
       CASE WHEN c.oid IS NOT NULL AND migration_role.oid IS NOT NULL
            THEN c.relowner = migration_role.oid
       END AS owned_by_migration_role
FROM expected_sequences e
LEFT JOIN pg_catalog.pg_namespace n ON n.nspname = 'blacx_pos'
LEFT JOIN pg_catalog.pg_class c
       ON c.relnamespace = n.oid
      AND c.relname = e.sequence_name
      AND c.relkind = 'S'
LEFT JOIN pg_catalog.pg_roles app ON app.rolname = 'blacx_pos_app'
LEFT JOIN pg_catalog.pg_roles migration_role ON migration_role.rolname = 'blacx_pos_migration'
ORDER BY e.sequence_name;

-- 5. Verify migration records and Bar seed.
WITH expected_migrations(app_name, migration_name) AS (
    VALUES
        ('accounts', '0001_initial'),
        ('accounts', '0002_user_must_change_password'),
        ('catalog', '0001_initial'),
        ('catalog', '0002_sellingpricehistory_catalog_price_option_effective_uniq'),
        ('employees', '0001_initial'),
        ('inventory', '0001_initial'),
        ('inventory', '0002_stockmovement_inventory_stockmovement_one_opening_per_item')
)
SELECT e.app_name,
       e.migration_name,
       dm.id IS NOT NULL AS applied
FROM expected_migrations e
LEFT JOIN blacx_pos.django_migrations dm
       ON dm.app = e.app_name
      AND dm.name = e.migration_name
ORDER BY e.app_name, e.migration_name;

-- Effective table privilege checks above must all show app UPDATE/DELETE/
-- TRUNCATE=false. Also verify the runtime role cannot acquire the migration
-- role, and that it is not a superuser.
SELECT app.rolname AS runtime_role,
       migration_role.rolname AS migration_role,
       CASE WHEN migration_role.oid IS NOT NULL
            THEN pg_catalog.pg_has_role(app.oid, migration_role.oid, 'MEMBER')
       END AS runtime_is_migration_role_member,
       app.rolsuper AS runtime_is_superuser
FROM pg_catalog.pg_roles app
LEFT JOIN pg_catalog.pg_roles migration_role
       ON migration_role.rolname = 'blacx_pos_migration'
WHERE app.rolname = 'blacx_pos_app';

SELECT code, name
FROM blacx_pos.inventory_stocklocation
WHERE code = 'bar';

-- 6. Verify no migration-created stock item or stock movement.
SELECT (SELECT count(*) FROM blacx_pos.inventory_stockitem) AS stock_item_count,
       (SELECT count(*) FROM blacx_pos.inventory_stockmovement) AS stock_movement_count;
