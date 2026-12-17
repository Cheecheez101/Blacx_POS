-- DBA REVIEW PROPOSAL ONLY. Do not execute as part of application development.
-- Apply only after reviewing both inventory migrations and confirming that
-- blacx_pos_migration owns the schema, tables and sequences, and blacx_pos_app
-- does not own or have CREATE privilege. This proposal adds no UPDATE, DELETE,
-- TRUNCATE, schema ownership or broad DDL privilege.
--
-- Append-only decision: INSERT-only runtime privileges are sufficient to
-- prevent ordinary application-role changes to stock movements and account
-- audit events; no trigger is proposed for this baseline. This depends on
-- blacx_pos_app not owning these objects and not inheriting/acquiring mutating
-- privileges through role membership. Verify effective rights, ownership and
-- memberships using the post-migration verification package. Migration owners
-- and PostgreSQL superusers remain trusted and can alter objects or bypass
-- ordinary runtime restrictions; Python model guards are not the DB boundary.
-- Do not add UPDATE/DELETE as a convenience. Consider a separately reviewed
-- trigger only if protection from other non-superuser write-capable roles is
-- required; a trigger is not a substitute for role separation.

BEGIN;

-- Schema access is required for every runtime table reference.
GRANT USAGE ON SCHEMA blacx_pos TO blacx_pos_app;

-- Existing Phase 2 grants already give blacx_pos_app SELECT on all tables.
-- Keep the explicit SELECT lines only if a DBA verifies they are absent.
GRANT SELECT ON TABLE
    blacx_pos.inventory_stocklocation,
    blacx_pos.inventory_stockitem,
    blacx_pos.inventory_stockmovement
TO blacx_pos_app;

-- Stock items and stock locations use BigAutoField sequences.
-- Grant only USAGE/SELECT; do not grant UPDATE or broad sequence privileges.
GRANT USAGE, SELECT ON SEQUENCE
    blacx_pos.inventory_stocklocation_id_seq,
    blacx_pos.inventory_stockitem_id_seq
TO blacx_pos_app;

-- The inventory UI/services insert stock items and immutable stock movements.
GRANT INSERT ON TABLE
    blacx_pos.inventory_stockitem,
    blacx_pos.inventory_stockmovement
TO blacx_pos_app;

-- Phase 2 already grants INSERT on account audit events and USAGE/SELECT on
-- every sequence. Do not repeat those privileges unless privilege verification
-- shows that either is absent.
-- Verify, do not add:
-- GRANT INSERT ON TABLE blacx_pos.accounts_accountauditevent TO blacx_pos_app;
-- GRANT USAGE ON SEQUENCE blacx_pos.accounts_accountauditevent_id_seq TO blacx_pos_app;
--
-- Required absence checks:
-- inventory_stocklocation/stockitem/stockmovement UPDATE, DELETE and TRUNCATE;
-- inventory UPDATE/DELETE at schema or table level;
-- CREATE on blacx_pos;
-- any table ownership or database CREATE privilege for blacx_pos_app.

COMMIT;
