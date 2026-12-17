-- SUPERSEDED: do not execute this legacy combined preflight.
-- Use PHASE3_CATALOGUE_PREFLIGHT_CURRENT.sql before migration and
-- PHASE3_CATALOGUE_POST_MIGRATION_VERIFY.sql only after explicit authorization.
-- The replacement scripts check object existence before privilege functions.
--
-- BLACX POS — CATALOGUE PRODUCTION DB PREFLIGHT
-- READ-ONLY ONLY. Run manually by an authorized DBA using a role with
-- read-only inspection privileges. Do not execute migrations or DML/DDL.
-- Target only database blacx_pos and schema blacx_pos.

-- 1. ROLE EXISTENCE AND ATTRIBUTES
SELECT rolname,
       rolcanlogin,
       rolsuper,
       rolcreatedb,
       rolcreaterole,
       rolreplication
FROM pg_catalog.pg_roles
WHERE rolname IN ('blacx_pos_app', 'blacx_pos_migration')
ORDER BY rolname;

-- Expected: exactly two rows. Both non-superuser, no CREATEDB/CREATEROLE,
-- and migration/app login as configured.

-- 2. DATABASE/SCHEMA OWNERSHIP AND ROLE SCHEMA PRIVILEGES
SELECT d.oid AS database_oid,
       d.datname,
       has_database_privilege('blacx_pos_app', d.datname, 'CREATE') AS app_database_create,
       has_database_privilege('blacx_pos_migration', d.datname, 'CREATE') AS migration_database_create
FROM pg_catalog.pg_database d
WHERE d.datname = 'blacx_pos';

SELECT n.nspname AS schema_name,
       pg_get_userbyid(n.nspowner) AS schema_owner,
       has_schema_privilege('blacx_pos_app', n.oid, 'USAGE') AS app_usage,
       has_schema_privilege('blacx_pos_app', n.oid, 'CREATE') AS app_create,
       has_schema_privilege('blacx_pos_migration', n.oid, 'USAGE') AS migration_usage,
       has_schema_privilege('blacx_pos_migration', n.oid, 'CREATE') AS migration_create
FROM pg_catalog.pg_namespace n
WHERE n.nspname = 'blacx_pos';

-- Expected: schema owner blacx_pos_migration, app USAGE=true/CREATE=false,
-- migration USAGE=true/CREATE=true, both database CREATE=false.

-- 3. EXISTING TABLE AND SEQUENCE OWNERSHIP
SELECT n.nspname AS schema_name,
       c.relname AS object_name,
       c.relkind AS object_kind,
       pg_get_userbyid(c.relowner) AS object_owner
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'blacx_pos'
  AND c.relkind IN ('r', 'p', 'S')
  AND c.relname IN (
      'accounts_accountauditevent',
      'accounts_user',
      'accounts_user_groups',
      'accounts_user_user_permissions',
      'auth_group',
      'auth_permission',
      'django_migrations',
      'django_session',
      'employees_employee',
      'inventory_stocklocation',
      'inventory_stockitem',
      'inventory_stockmovement',
      'catalog_productcategory',
      'catalog_product',
      'catalog_productsellingoption',
      'catalog_sellingpricehistory',
      'accounts_accountauditevent_id_seq',
      'accounts_user_id_seq',
      'accounts_user_groups_id_seq',
      'accounts_user_user_permissions_id_seq',
      'auth_group_id_seq',
      'auth_permission_id_seq',
      'django_migrations_id_seq',
      'django_session_id_seq',
      'employees_employee_id_seq',
      'inventory_stocklocation_id_seq',
      'inventory_stockitem_id_seq',
      'catalog_productcategory_id_seq',
      'catalog_product_id_seq',
      'catalog_productsellingoption_id_seq',
      'catalog_sellingpricehistory_id_seq'
  )
ORDER BY c.relkind, c.relname;

-- Expected after migration: migration role owns every listed existing/new
-- catalogue, inventory and account table/sequence. App role owns none.

-- 4. APP RUNTIME PRIVILEGES ON CATALOGUE TABLES
WITH object_names(object_name) AS (
    VALUES
        ('catalog_productcategory'),
        ('catalog_product'),
        ('catalog_productsellingoption'),
        ('catalog_sellingpricehistory')
)
SELECT o.object_name,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || o.object_name,
           'SELECT'
       ) AS can_select,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || o.object_name,
           'INSERT'
       ) AS can_insert,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || o.object_name,
           'UPDATE'
       ) AS can_update,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || o.object_name,
           'DELETE'
       ) AS can_delete,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || o.object_name,
           'TRUNCATE'
       ) AS can_truncate
FROM object_names o
ORDER BY o.object_name;

-- Required:
-- ProductCategory: SELECT=true, INSERT=true, UPDATE=true, DELETE=false, TRUNCATE=false.
-- Product: SELECT=true, INSERT=true, UPDATE=true, DELETE=false, TRUNCATE=false.
-- SellingOption: SELECT=true, INSERT=true, UPDATE=true, DELETE=false, TRUNCATE=false.
-- PriceHistory: SELECT=true, INSERT=true, UPDATE=false, DELETE=false, TRUNCATE=false.

-- 5. CATALOGUE SEQUENCE PRIVILEGES
WITH sequence_names(sequence_name) AS (
    VALUES
        ('catalog_productcategory_id_seq'),
        ('catalog_product_id_seq'),
        ('catalog_productsellingoption_id_seq'),
        ('catalog_sellingpricehistory_id_seq')
)
SELECT s.sequence_name,
       has_sequence_privilege(
           'blacx_pos_app',
           'blacx_pos.' || s.sequence_name,
           'USAGE'
       ) AS can_usage,
       has_sequence_privilege(
           'blacx_pos_app',
           'blacx_pos.' || s.sequence_name,
           'SELECT'
       ) AS can_select
FROM sequence_names s
ORDER BY s.sequence_name;

-- Required: USAGE=true and SELECT=true for each BigAutoField sequence.

-- 6. AUDIT TABLE AND SEQUENCE PRIVILEGES
SELECT has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.accounts_accountauditevent',
           'SELECT'
       ) AS audit_select,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.accounts_accountauditevent',
           'INSERT'
       ) AS audit_insert,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.accounts_accountauditevent',
           'UPDATE'
       ) AS audit_update,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.accounts_accountauditevent',
           'DELETE'
       ) AS audit_delete,
       has_sequence_privilege(
           'blacx_pos_app',
           'blacx_pos.accounts_accountauditevent_id_seq',
           'USAGE'
       ) AS audit_sequence_usage,
       has_sequence_privilege(
           'blacx_pos_app',
           'blacx_pos.accounts_accountauditevent_id_seq',
           'SELECT'
       ) AS audit_sequence_select;

-- Required: SELECT=true, INSERT=true, UPDATE=false, DELETE=false,
-- sequence USAGE=true and SELECT=true.

-- Grant rationale:
-- USAGE(schema) is required to address any object in blacx_pos.
-- SELECT catalog tables is required for catalogue list/detail/read UI.
-- INSERT/UPDATE ProductCategory, Product and ProductSellingOption are required
-- for create/edit/deactivation workflows.
-- INSERT SellingPriceHistory is required because price history is append-only.
-- UPDATE/DELETE are not required on SellingPriceHistory.
-- Catalogue sequence USAGE/SELECT is required for Django BigAutoField inserts.
-- Audit INSERT is required for catalogue actions to commit audit rows.
-- Audit sequence USAGE/SELECT is required for the audit BigAutoField.
-- No grant for CREATE, DDL, TRUNCATE or DELETE catalogue objects is required.

-- 7. CONFIRM NO APP TABLE/SEQUENCE OWNERSHIP
SELECT
    (SELECT count(*)
       FROM pg_catalog.pg_tables
      WHERE schemaname = 'blacx_pos'
        AND tableowner = 'blacx_pos_app') AS app_owned_tables,
    (SELECT count(*)
       FROM pg_catalog.pg_class c
       JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
      WHERE n.nspname = 'blacx_pos'
        AND c.relkind = 'S'
        AND pg_get_userbyid(c.relowner) = 'blacx_pos_app') AS app_owned_sequences;

-- Required: both counts zero.

-- 8. MIGRATION ROLE OBJECT PRIVILEGES AND OWNERSHIP
SELECT has_schema_privilege(
           'blacx_pos_migration',
           'blacx_pos',
           'USAGE'
       ) AS migration_schema_usage,
       has_schema_privilege(
           'blacx_pos_migration',
           'blacx_pos',
           'CREATE'
       ) AS migration_schema_create,
       has_database_privilege(
           'blacx_pos_migration',
           'blacx_pos',
           'CREATE'
       ) AS migration_database_create;

-- Required: schema USAGE=true and CREATE=true, database CREATE=false.

-- 9. EXISTING INVENTORY AND ACCOUNT PRIVILEGES PRESERVED
WITH inventory_tables(table_name) AS (
    VALUES
        ('inventory_stocklocation'),
        ('inventory_stockitem'),
        ('inventory_stockmovement')
)
SELECT t.table_name,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || t.table_name,
           'SELECT'
       ) AS can_select,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || t.table_name,
           'INSERT'
       ) AS can_insert,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || t.table_name,
           'UPDATE'
       ) AS can_update,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || t.table_name,
           'DELETE'
       ) AS can_delete
FROM inventory_tables t
ORDER BY t.table_name;

-- Required inventory foundation:
-- StockLocation: SELECT=true, INSERT=false, UPDATE=false, DELETE=false.
-- StockItem: SELECT=true, INSERT=true, UPDATE=false, DELETE=false.
-- StockMovement: SELECT=true, INSERT=true, UPDATE=false, DELETE=false.
-- Confirm inventory sequences retain the Phase 2 USAGE/SELECT grant.

WITH account_tables(table_name) AS (
    VALUES
        ('accounts_user'),
        ('employees_employee'),
        ('django_session'),
        ('accounts_user_groups'),
        ('accounts_accountauditevent')
)
SELECT a.table_name,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || a.table_name,
           'SELECT'
       ) AS can_select,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || a.table_name,
           'INSERT'
       ) AS can_insert,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || a.table_name,
           'UPDATE'
       ) AS can_update,
       has_table_privilege(
           'blacx_pos_app',
           'blacx_pos.' || a.table_name,
           'DELETE'
       ) AS can_delete
FROM account_tables a
ORDER BY a.table_name;

-- Required account boundary:
-- accounts_user: SELECT/INSERT/UPDATE=true, DELETE=false.
-- employees_employee: SELECT/INSERT/UPDATE=true, DELETE=false.
-- django_session: SELECT/INSERT/UPDATE/DELETE=true.
-- accounts_user_groups: SELECT/INSERT/DELETE=true, UPDATE=false.
-- accounts_accountauditevent: SELECT/INSERT=true, UPDATE/DELETE=false.

WITH preserved_sequences(sequence_name) AS (
    VALUES
        ('accounts_accountauditevent_id_seq'),
        ('accounts_user_id_seq'),
        ('accounts_user_groups_id_seq'),
        ('accounts_user_user_permissions_id_seq'),
        ('auth_group_id_seq'),
        ('auth_permission_id_seq'),
        ('django_session_id_seq'),
        ('employees_employee_id_seq'),
        ('inventory_stocklocation_id_seq'),
        ('inventory_stockitem_id_seq')
)
SELECT p.sequence_name,
       has_sequence_privilege(
           'blacx_pos_app',
           'blacx_pos.' || p.sequence_name,
           'USAGE'
       ) AS can_usage,
       has_sequence_privilege(
           'blacx_pos_app',
           'blacx_pos.' || p.sequence_name,
           'SELECT'
       ) AS can_select
FROM preserved_sequences p
ORDER BY p.sequence_name;

-- Required: both USAGE and SELECT must remain true for preserved sequences.

-- 10. POST-MIGRATION CATALOGUE EXPECTATIONS
-- Run these only after explicit catalogue migration authorization and after
-- blacx_pos_migration has completed catalog.0001/0002.
SELECT c.relname AS table_name,
       pg_get_userbyid(c.relowner) AS table_owner
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'blacx_pos'
  AND c.relkind IN ('r', 'p')
  AND c.relname IN (
      'catalog_productcategory',
      'catalog_product',
      'catalog_productsellingoption',
      'catalog_sellingpricehistory'
  )
ORDER BY c.relname;

SELECT c.relname AS sequence_name,
       pg_get_userbyid(c.relowner) AS sequence_owner
FROM pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'blacx_pos'
  AND c.relkind = 'S'
  AND c.relname IN (
      'catalog_productcategory_id_seq',
      'catalog_product_id_seq',
      'catalog_productsellingoption_id_seq',
      'catalog_sellingpricehistory_id_seq'
  )
ORDER BY c.relname;

-- Required: exactly four tables and four sequences, all owned by
-- blacx_pos_migration.

-- 11. OWNER ACCOUNT AND CATALOGUE DATA PRESERVATION CHECK
-- Migrations must not create employees/users/groups or catalogue rows.
SELECT count(*) AS existing_owner_accounts
FROM blacx_pos.accounts_user u
JOIN blacx_pos.accounts_user_groups ug ON ug.user_id = u.id
JOIN blacx_pos.auth_group g ON g.id = ug.group_id
WHERE g.name = 'Owner';

-- Compare to the pre-migration count. The catalogue migrations contain no
-- RunPython data operation and must not change this count.

