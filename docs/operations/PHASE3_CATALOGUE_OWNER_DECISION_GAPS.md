# BLACX POS — Catalogue Foundation Owner Decision Gap Report

**Status:** No owner approvals are inferred.

This report separates the SRS requirements, TDD proposals and unresolved decisions
that block operational catalogue/inventory integration. The catalogue foundation
is implemented; no business product or stock mapping is implied.

## 1. Product identity and SKU granularity

| Topic | Status | Required owner decision |
|---|---|---|
| Brand and category | SRS FR-PROD-001/002 requires configurable categories and products. | No approved initial category/Product catalog exists. |
| Brand/variant | TDD identifies Product category/name/unit/status. | Should brand, flavour and keg variety be separate Products or attributes/options? |
| Bottle size | SRS FR-PROD-005 gives 250 ml, 350 ml, 750 ml and 1 litre examples. | Is each size a separate Product or one Product with selling options/packages? |
| SKU/code scope | Not specified in the SRS/TDD. | What uniqueness scope and code format should a commercial SKU use? |
| Stock identity | TDD StockItem may link to Product; current StockItem stores code/name directly. | Which identity owns the existing codes/names, and how are historical StockItems mapped? |

## 2. Categories

SRS FR-PROD-001 provides examples (keg, bottled beer, spirits, vodka, gin, whisky,
soft drinks, water, energy drinks and wines). It permits management to add, rename
and deactivate categories.

Unresolved:

- Initial category seed list.
- Category code format and normalized-name uniqueness.
- Whether category rename changes historical records or only display names.
- Whether category deactivation hides Products or only prevents new assignment.
- Whether category changes require manager approval.

## 3. Selling options and quantities

SRS FR-PROD-003 allows different selling options; FR-PROD-004/006/007 specify 30 ml
default shots, half-bottle support and 250 ml/500 ml/1.5 litre keg examples.

Unresolved:

- Exact initial options and their Decimal quantities.
- Whether shot size is 30 ml globally or configurable per spirit Product.
- Whether half-bottle price is half full-bottle price or independently configured.
- Whole-bottle quantities and units for beer, wine and soft drinks.
- Whether configurable options may include an unstocked/recipe product.
- The stock deduction event and cancellation/return behavior.

## 4. Base stock units and decimal precision

SRS FR-STOCK-005 requires packaging conversion. TDD requires decimal/integer base
units and millilitres for volume.

Recommended owner selections (not approvals):

- `ml` for spirit pours, partial bottles and keg beer.
- `each` for sealed bottles/cans sold and counted individually.
- likely `ml` or `each` for wine and soft drinks according to how they are sold,
  to be confirmed.
- Retain 3 decimal places for stock quantity and 4 for unit cost, subject to owner
  approval of the actual precision.

Unresolved:

- Precision for each base unit.
- Rounding for serving quantities and package conversions.
- Bottle-level reserved stock where a product may be both sold whole and poured.
- Whether purchase packaging conversion factors are effective-dated or changed
  in place.

## 5. Product-to-StockItem relationship

The TDD recommends `StockItem.location`, `StockItem.product`, tracked quantity and
WAC. It does not approve a cardinality rule or migration mapping.

Recommended target:

- One tracked StockItem per Product per location.
- In the initial release, one StockItem per tracked Product at the Bar.
- Untracked commercial Product: no StockItem.
- Future locations: a separate StockItem for the same Product.

Unresolved:

- Which existing StockItems map to which Products.
- Whether `StockItem.code/name/base_unit` remain inventory fields or become
  Product-owned fields.
- Whether a bottle sold both whole and as pours needs one or multiple StockItems.
- Whether composite/recipe Products deduct multiple StockItems.
- Whether there is any legitimate one-Product/multiple-independent-balance case.

## 6. Composite and recipe products

The SRS and TDD do not establish recipe/BOM behavior for cocktails or mixed drinks.
No BOM model is approved.

Unresolved:

- Whether initial catalogue includes cocktails or only direct products.
- If recipes are required, which ingredients and quantities compose one sale.
- How recipe cost and WAC are calculated.
- Whether a recipe Product has its own StockItem or only component stock deductions.

## 7. Product activation and deactivation

SRS FR-PROD-002 allows add/edit/deactivate.

Unresolved:

- Immediate sell-through block or permitted sell-through.
- Whether inactive Products may still be received, returned, adjusted or counted.
- How existing unpaid bills containing an inactive Product behave.
- Whether category/product reactivation is permitted and who authorizes it.
- UI visibility for inactive catalogue records.

## 8. Effective-dated selling prices

SRS FR-PROD-009 requires old/current price history and protects existing unpaid
bill prices.

Unresolved:

- Exact approval authority and two-person/manager rules.
- Effective timestamp and business-day behavior.
- Currency precision and tax-inclusive/exclusive accounting.
- Offline price-change authority and conflict policy.
- Whether future/draft price versions are needed.

The no-retroactive-price rule is explicit: existing unpaid bills retain original
bill-item snapshots.

## 9. Supplier-product relationship

SRS FR-SUP-001 requires supplier products and purchase prices but does not define
the cardinality or preferred supplier.

Unresolved:

- Multiple suppliers per Product.
- Preferred supplier per Product/location.
- Supplier-specific Product codes and descriptions.
- Supplier purchase packages and Decimal conversion factors.
- Supplier effective-dated price history and price approval.
- Multiple package types for one SupplierProduct.
- Purchase currency, discount and tax treatment.

These are future implementation decisions, not approved supplier models.

## 10. Keg policy

SRS FR-KEG-001 through FR-KEG-007 establishes physical keg identity, brand/type,
capacity, receipt, opening, exact serving deduction, finish, known wastage,
unexplained volume and variance reporting.

Unresolved:

- Initial keg capacities and varieties.
- Whether Dark/Regular are separate Products.
- Whether the keg container is inventory, deposit-bearing, returnable or outside
  stock.
- Opening/finish confirmation procedure and responsible employee.
- Handling of remaining volume and reconnected kegs.
- Whether unknown variance requires manager review and how it is benchmarked.
- Idempotent deduction key shared by serving line and KegMovement.

## 11. Source inconsistencies

1. **Stock identity gap:** TDD says StockItem has a Product FK; current
   `StockItem` stores code/name directly.
2. **Unit ownership gap:** TDD lists `unit` on Product while current StockItem
   has `base_unit`; the canonical inventory unit must be defined once.
3. **Supplier relationship gap:** SRS requires supplier product/purchase data,
   but TDD Supplier and Delivery structures lack a SupplierProduct join.
4. **Deduction timing gap:** The SRS does not approve the TDD's proposed
   reservation/served-confirmation transition.
5. **Database assumption gap:** Inventory migrations have been applied according
   to the current task's stated state. The live database was not independently
   queried during this review; any future relationship migration must not assume
   empty StockItem tables or silently create Product mappings.
6. **Keg/Catalog gap:** The TDD separately defines keg entities and general
   selling options, without an explicit approved relationship for keg size,
   capacity and StockItem.

## 12. Dependency and implementation readiness

The Catalogue foundation is implemented, but no initial business catalogue or
Product-to-StockItem relationship is inferred by that code. Owner decisions in
identity/SKU, units, selling options, stock integration and deactivation still
block operational catalogue/inventory integration. Supplier decisions remain
separate; supplier relationships must not be designed into Product as a single
supplier.

Proceed only with this sequence after approvals:

1. Record all approved decisions in `DECISION_LOG.md`.
2. Establish a reviewed data map for existing StockItems.
3. Preserve the implemented Catalogue models and effective-dated price history;
   do not invent initial products, units or prices.
4. Add the additive StockItem Product relationship migration after explicit
   decisions and an approved data map.
5. Review catalogue runtime grants and migration permissions.
6. Test catalogue, migration, deactivation, prices and StockItem constraints.
7. Stop before supplier, delivery, WAC, sales, keg or stock-deduction modules.
