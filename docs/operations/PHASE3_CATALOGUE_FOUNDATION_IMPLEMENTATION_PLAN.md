# BLACX POS — Catalogue Foundation Implementation Plan

**Status:** Planning only. Not authorized for implementation.

This plan defines the next possible module. It does not approve unresolved owner
choices, create a migration or implement catalogue/supplier code.

## 1. Existing implementation findings

- The project has modular Django apps for accounts and employees, plus the Phase 3
  inventory app. There is no `catalog` app.
- `inventory.StockLocation` is the initial location model. Migration `0001_initial`
  creates and seeds `Bar`.
- `inventory.StockItem` currently stores `code`, `name`, `base_unit`, `location` and
  `created_by`. It has no catalogue Product foreign key or WAC field.
- `inventory.StockMovement` is append-only in Python and stores a Decimal quantity
  delta, optional unit cost, reason, source type/id, actor and verifier.
- Inventory migration `0001_initial` and `0002_stockmovement_one_opening_per_item`
  are preserved and remain unapplied. Migration `0001` contains a data-preserving
  `get_or_create` seed for the Bar location.
- The TDD proposes separate `catalog` and `inventory` ownership. The architecture
  states that catalogue owns products, selling options and prices while inventory
  owns location-specific stock and movements.
- No Supplier or SupplierProduct app/model exists.

## 2. Owner decisions that block implementation

Implementation must wait for explicit entries in `docs/DECISION_LOG.md`.

| Domain | Blocking owner decision |
|---|---|
| Product identity | How brands, sizes, flavours and keg varieties map to separate Products versus attributes/options. |
| SKU granularity | Whether a bottle size or package variant is a separate SKU/Product and whether codes are unique globally or within category/location. |
| Categories | Initial category list and category activation rules; category naming/status editing policy. |
| Selling options | Whole bottle, half bottle, shot and keg serving values; independent or calculated prices; option activation. |
| Base units | Canonical unit for bottled beer, spirits, soft drinks and kegs; decimal quantity precision and rounding policy. |
| Stock relationship | One StockItem per tracked Product/location; handling of untracked Products. |
| Composite products | Whether cocktails/recipes exist in the initial release and, if they do, component stock deductions. |
| Deactivation | Whether inactive Products disappear immediately or permit sell-through, receipts, returns, counts or adjustments. |
| Price history | Approval authority, effective-time rules, currency precision and whether draft/future price changes are supported. |
| Existing StockItems | How each existing StockItem maps to a Product; no fuzzy or silent mapping is permitted. |
| Selling deduction | Whether committed bill items reserve stock and deduct only on served/consumed confirmation. |
| Cancel/return | Abandoned-bill release, unconsumed cancellation and eligible-return restoration behavior. |
| Supplier relationship | Multiple suppliers per Product and whether a preferred supplier is needed. |
| Keg identity | Physical keg versus keg Product/StockItem identity, initial capacities and Product varieties. |

## 3. SRS, TDD and approval status

**SRS-stated:**

- Configurable product categories and Product management.
- Product selling options and configurable prices.
- Stock only in the initial Bar location, with future location expansion.
- Whole/half bottles and configurable spirit/keg serving sizes.
- Historical selling prices must protect existing unpaid bills.
- Deactivated products and historical stock/transactions must be retained.
- Stock reconciliation considers sales, returns, wastage, complimentary items and
  approved adjustments.
- Keg received/opened/finished events and separate known/unexplained volume.

**TDD proposals:**

- Separate `catalog`, `inventory`, `kegs`, `sales` and `suppliers` apps.
- `ProductSellingOption` includes a stock deduction quantity.
- Effective-dated `PriceHistory`.
- Stock reservation on bill commit and deduction on served/consumed confirmation.
- One StockItem per Product/location.
- Additive catalogue-to-inventory linkage migration.

**Owner approval currently explicit:**

- Python/Django/PostgreSQL and modular Django foundation.
- Existing Phase 1 project direction.
- The Project is authorized to proceed.
- No catalogue identity, SKU granularity, base-unit, selling-option, stock-link,
  composite-product, supplier-preference or keg policy has been explicitly
  recorded in `Decision Log`.

## 4. Recommended target models

The following is a model plan, not an implementation.

### ProductCategory

- Stable UUID or BigAutoField primary key.
- `code`, `name`, `is_active`, timestamps and actor fields.
- Database uniqueness for code and normalized name.
- Protect/delete rather than hard delete; category deactivation must not delete
  Products.

### Product

- Stable immutable ID.
- `category`, `name`, `sku/code`, `is_active`, `is_stock_tracked`, base-unit
  reference or canonical inventory unit field.
- Explicit product description/variant fields only after owner approval.
- Protect on references; deactivation is a status transition.
- Unique code within the approved identity scope.

### ProductSellingOption

- `product`, `name/code`, `quantity`, `quantity_unit`, `is_active`.
- `quantity` is Decimal and must be positive.
- `quantity_unit` must resolve to the associated StockItem base unit or be a
  formally defined equivalent (for example, all keg/spirit quantities in ml).
- Unique `(product, code)` and reject duplicate active option names.
- Do not store supplier purchase packaging here.

### Effective-dated PriceHistory

- `selling_option`, `unit_price`, `currency`, `effective_at`, `previous/current`
  values or append-only versioning, actor, reason/approval and timestamps.
- Use Decimal for price and currency precision.
- New price versions apply only to new orders and cannot rewrite existing bills.
- Historical source snapshots belong in sales, not mutable catalogue records.

### StockItem integration

- Add a nullable or non-null approved `product` foreign key to `StockItem`.
  The final nullability depends on whether untracked products are possible.
- Enforce one StockItem per tracked Product/location:
  `UniqueConstraint(fields=["product", "location"], condition=Q(product__isnull=False))`.
- Add database protection against deleting a referenced Product/StockItem.
- Preserve `code`, `name` and `base_unit` until an owner-approved data map confirms
  whether these become catalogue-owned fields or remain inventory labels.

## 5. Additive migration and data-preservation strategy

1. Do not edit or replace `inventory.0001_initial` or
   `inventory.0002_stockmovement_inventory_stockmovement_one_opening_per_item`.
2. Add a separate catalogue app migration with category, product, option and price
   history tables.
3. Add a later additive inventory migration depending on the catalogue migration.
   It should add nullable `product` first, then a reviewed data-mapping step, then
   constraints only after every existing StockItem is mapped.
4. Review migration state in `django_migrations`; do not assume no stock rows exist.
5. Inventory data mapping must be explicit and reviewable:
   - export unmapped StockItems;
   - DBA/owner or authorized data steward approves each code/name-to-Product map;
   - migration or a separately reviewed data command creates only approved maps;
   - preserve original code/name and audit data.
6. Do not use fuzzy name matching, silent creation of Products or automatic deletion
   of unmapped StockItems.
7. Enforce uniqueness and the final foreign key only after mapping verification.
   Where data cannot be mapped safely, leave the migration blocked and report the
   unmapped rows.
8. Migration execution belongs only to `blacx_pos_migration`; runtime grants are
   separate DBA-approved least-privilege additions.

## 6. Permissions and audit

Recommended permission model for later implementation, subject to owner approval:

- Owner/Manager: create, edit, activate/deactivate and approve catalogue changes.
- Manager: effective selling-option and price history management.
- Bartender/Waiter: catalogue read only as required by POS workflows.
- Sensitive price and deactivation actions require audit metadata with actor,
  timestamp, reason and before/after values.
- Price changes and deactivation must be append-only or status/history based.
- Existing bill snapshots and stock movements must not change when catalogue
  records are edited.

The final permission matrix remains an open decision. Do not grant runtime database
UPDATE/DELETE for catalogue records unless an explicit table-scoped grant is
reviewed. The initial runtime role does not need supplier or sales permissions.

## 7. Focused testing plan

Before implementation acceptance, add isolated SQLite unit tests for:

- Category create, edit, unique constraints and deactivate without Product deletion.
- Product create/edit/deactivate and unique code behavior.
- Multiple active selling options for one Product.
- Positive Decimal quantity on every stock-deducting selling option.
- Reject option quantities with incompatible units or non-positive values.
- Effective-dated price history; latest and historical effective prices.
- Price changes do not alter existing bill snapshots.
- One StockItem per tracked Product/location; duplicate relation rejection.
- Untracked Product behavior and mapped/unmapped StockItem behavior.
- Existing StockItem migration/data preservation with sample mapped and unmapped rows.
- Deactivated Product cannot create new sales only if that owner rule is approved.
- Catalogue audit event actor, reason, before/after values and timestamp.
- Permission restrictions for Owner, Manager, Bartender and Waiter.
- Migration drift and rollback of catalogue+StockItem integration where supported.

## 8. Acceptance criteria

Catalogue foundation is not complete until:

1. Approved owner decisions are recorded in `DECISION_LOG.md`.
2. A data map exists for existing StockItems or the implementation explicitly
   supports no existing StockItems with migration verification.
3. Category, Product and selling options are configurable only by authorized roles.
4. Every selling option has Decimal quantity semantics and does not infer supplier
   packaging.
5. Price history is effective-dated and preserves historical values.
6. Deactivation is reversible/status-based and preserves historical records.
7. The Product-to-StockItem uniqueness constraint is enforced at the database level.
8. Existing migrations are preserved and additive migrations pass isolated tests.
9. Focused and complete unit suites pass.
10. Django checks and migration drift checks pass.

## 9. Dependencies and recommended next implementation

Dependencies:

- Owner decisions for identity/SKU, units/precision, selling options, stock
  relation, composites, deactivation and price policy.
- Approval of an explicit StockItem mapping strategy.
- Supplier module may begin only after catalogue/StockItem integration is complete.
- Sales deductions remain blocked until stock reservation/deduction timing is
  approved.

Recommended next implementation task:

1. Obtain and record the owner decisions.
2. Implement only the catalogue foundation: Category, Product, SellingOption and
   effective-dated price history.
3. Add the additive StockItem Product mapping as a separate migration/task after
   catalogue models exist.

Do not implement SupplierProduct, packaging, deliveries, WAC, COGS or sales in this
task.
