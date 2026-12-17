-- DBA REVIEW PROPOSAL ONLY. Do not execute as part of application development.
-- Apply only after reviewing catalog.0001_initial and confirming the dedicated
-- blacx_pos schema and migration ownership. No table ownership, schema CREATE,
-- DELETE, TRUNCATE, broad DDL or broad DML privilege is requested.

BEGIN;

GRANT USAGE ON SCHEMA blacx_pos TO blacx_pos_app;

-- Existing Phase 2 default privileges should already give SELECT on future tables.
-- Retain these explicit SELECT lines only if DBA verification shows they are absent.
GRANT SELECT ON TABLE
    blacx_pos.catalog_productcategory,
    blacx_pos.catalog_product,
    blacx_pos.catalog_productsellingoption,
    blacx_pos.catalog_sellingpricehistory
TO blacx_pos_app;

-- Catalogue category/Product management and selling-option management require
-- insert and status/edit updates.
GRANT INSERT ON TABLE
    blacx_pos.catalog_productcategory,
    blacx_pos.catalog_product,
    blacx_pos.catalog_productsellingoption
TO blacx_pos_app;

GRANT UPDATE ON TABLE
    blacx_pos.catalog_productcategory,
    blacx_pos.catalog_product,
    blacx_pos.catalog_productsellingoption
TO blacx_pos_app;

-- Selling prices are immutable append-only history rows.
GRANT INSERT ON TABLE
    blacx_pos.catalog_sellingpricehistory
TO blacx_pos_app;

-- BigAutoField sequences required by Django catalogue inserts.
GRANT USAGE, SELECT ON SEQUENCE
    blacx_pos.catalog_productcategory_id_seq,
    blacx_pos.catalog_product_id_seq,
    blacx_pos.catalog_productsellingoption_id_seq,
    blacx_pos.catalog_sellingpricehistory_id_seq
TO blacx_pos_app;

-- Existing Phase 2 audit privileges must remain in place.
GRANT INSERT ON TABLE
    blacx_pos.accounts_accountauditevent
TO blacx_pos_app;
GRANT USAGE, SELECT ON SEQUENCE
    blacx_pos.accounts_accountauditevent_id_seq
TO blacx_pos_app;

COMMIT;
