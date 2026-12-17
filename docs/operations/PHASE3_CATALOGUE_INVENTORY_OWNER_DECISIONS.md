# BLACX POS — Catalogue and Inventory Owner Decision Register

**Status:** For owner decision. Every recommendation below is unapproved unless
separately recorded in `docs/DECISION_LOG.md`.

**Purpose:** Resolve Product, ProductSellingOption, StockItem and supplier-product
relationships before catalogue/inventory integration or supplier implementation.
This register records decisions needed; it does not authorize implementation,
migrations or database changes.

## 1. Source status

- **SRS:** Version 1.0 is a Requirements Draft. Its stated requirements are the
  requirements baseline, but the exact initial catalogue, selling sizes and prices
  remain open in the Decision Log.
- **TDD:** Sections 3.3 and 3.5 propose separate catalogue and inventory models.
  Section 4.2's recommendation to reserve stock when a bill item is committed and
  deduct it when served/consumed is a proposal, not an approved business rule.
- **Architecture:** `catalog` owns categories, products, selling options and prices;
  `inventory` owns location-specific stock and movements; `suppliers` owns supplier
  and receiving records.
- **Current implementation:** Catalogue models for categories, products, selling
  options and selling-price history exist alongside inventory's `StockLocation`,
  `StockItem` and `StockMovement`. There is still no Product-to-StockItem foreign
  key and no supplier app. The current task reports the catalogue and inventory
  migrations applied; this review did not query the live database.
- **Approval rule:** Recommended defaults below are choices for the owner, not
  decisions made by this document. Record accepted choices and the approver/date in
  the Decision Log before implementing affected schemas or workflows.

## 2. Owner decision register

For each row, record: **Approve recommendation / Modify / Defer**, decision and
reason, approver, and date.

| ID | Decision and source | Recommended default — not approved | Owner decision required |
|---|---|---|---|
| CAT-01 | Product identity. SRS FR-PROD-001/002 requires configurable categories and products; FR-PROD-005/008 gives bottle-size and keg-variety examples. | A Product represents one commercial, stockable brand/variant/size. Treat distinct brand, flavour/variety, or package content that has a different stock identity as a distinct Product; categories classify Products and do not replace them. | Confirm whether different bottle sizes, flavours and keg varieties are distinct Products, and whether any are attributes/options of one Product instead. |
| CAT-02 | Product and selling options. SRS FR-PROD-003 through 008 explicitly supports multiple options per Product, each with a configurable price. | One Product may have many ProductSellingOptions. An option is a way to sell that Product, not a second Product or StockItem. Store its Decimal quantity in the Product's inventory base unit. | Confirm the initial options by product (whole bottle, selected half bottles, shots, keg servings), serving values and whether half-bottle price is half the full-bottle price or independently configured. |
| CAT-03 | Composite/recipe products. No explicit recipe/BOM requirement was found in the reviewed SRS/TDD scope. | Do not include multi-ingredient recipe deductions in the initial catalogue. If required, add an explicit recipe/component model rather than silently making one sale deduct several StockItems. | Are cocktails, mixed drinks or other recipe-based products required in the initial release? If yes, which ingredients and costing/stock rules apply? |
| INV-01 | Product-to-stock cardinality. TDD lists StockItem with both product and location; it does not define cardinality. | One StockItem per tracked Product per StockLocation, enforced by unique `(product, location)`. With the initial single Bar location, a tracked Product has one StockItem; an untracked Product has none. Multiple StockItems for one Product are only for separate future locations, not supplier packages. | Approve this relationship or identify any product that needs multiple independently counted/costed stock items at the same location. |
| INV-02 | Base unit and precision. SRS FR-STOCK-005 requires package conversions; the TDD requires decimal/integer base quantities and volume in millilitres. | Use `each` for sealed bottles/cans sold whole; use `ml` for spirits sold by shots/partial bottle and for keg beer. Use one canonical base unit per StockItem. Retain the current ledger's quantity precision of 3 decimal places and unit-cost precision of 4 as the provisional technical default; use Decimal throughout. | Confirm units per initial Product, allowed fractional quantities, precision/rounding and whether the existing precision is adequate for counts, serving volumes and purchase conversions. |
| INV-03 | Supplier packaging conversion. SRS FR-STOCK-004/005 requires purchase packaging and converted quantity to be retained. | Model purchase packaging per SupplierProduct, separately from ProductSellingOption. Store a Decimal factor in StockItem base units per purchase package (for example, one crate = 24 `each`) and snapshot package name, factor, package count and converted quantity on each completed delivery line. Never recalculate old deliveries from a changed conversion. | Confirm who may configure/approve conversion factors, whether a factor change takes effect immediately or from an effective date, and how broken/mixed packages are received. |
| CAT-04 | Stock deduction and cancellation. SRS requires stock reconciliation and return eligibility; TDD §4.2 proposes reservation at bill commit and deduction on served/consumed confirmation. | Retain the TDD proposal for owner review: reserve on committed bill item, deduct once on bartender served/consumed confirmation, release an unserved cancellation without a stock movement. A served item follows return/wastage rules; only an eligible unopened return restores sellable stock. | Approve or change the reservation/deduction event, the confirming role, abandoned-bill handling and cancellation behavior. Treat the TDD timing as unapproved until recorded. |
| CAT-05 | Product deactivation. SRS FR-PROD-002 requires deactivation; it does not define sell-through or purchasing behavior. | Deactivate rather than delete. Preserve StockItems, movements, supplier links, prices, bills and delivery history. Default to hiding inactive Products from new order entry; do not zero or delete remaining stock. | Does deactivation block new sales immediately or permit sell-through? May a deactivated Product still be received, returned, adjusted or counted? |
| CAT-06 | Product and selling-price history. SRS FR-PROD-009 requires price changes to retain old/new prices, manager and effective time; existing unpaid bills retain their charged prices. | Keep effective-dated price history on ProductSellingOption. New approved prices apply only to new orders; existing unpaid bills keep immutable price snapshots. Product/category edits and deactivation do not rewrite bill or delivery snapshots. | Confirm who approves price changes, whether any effective-date or offline constraints apply, and the currency/rounding policy. The no-retroactive-price rule is SRS-stated, not an open recommendation. |
| SUP-01 | Multiple suppliers. SRS FR-SUP-001 says each supplier may have products supplied and purchase prices; it does not explicitly say whether one Product may have several suppliers. | Support many-to-many Supplier–Product through SupplierProduct. Keep supplier-specific product code/description and active state on the join, rather than storing one supplier on Product. | Confirm multiple suppliers per Product and whether a preferred supplier is needed. Recommendation: allow multiple; omit preferred-supplier policy initially unless approved. |
| SUP-02 | Supplier packaging, codes and prices. SRS requires supplier products, purchase prices and delivery history; TDD §3.7 has Supplier/Invoice/Payment but no SupplierProduct model. | Give each SupplierProduct one or more supplier-specific purchase packages, each with a Decimal conversion to the inventory base unit and a price history. Snapshot supplier code/description, package, conversion and purchase cost on the immutable completed delivery line. | Confirm whether prices are tracked per package, how effective dates/price changes are approved, and whether discounts or multiple purchase currencies are required. Do not treat a current supplier price as the historical cost of a completed delivery. |
| KEG-01 | Keg identity, size and stock unit. SRS FR-KEG-001 requires each received keg's unique ID, brand/type, capacity and purchase cost; FR-PROD-007 lists initial serving sizes 250 ml, 500 ml and 1.5 litre. | Model a keg as a physical keg/session attached to the Product's StockItem, not as a duplicate Product for every physical keg. Use `ml` as the inventory base unit for keg beverages. Keep serving sizes as ProductSellingOptions; keep each keg's capacity and received cost on its physical receipt/session record. | Confirm actual keg capacities/varieties, whether capacities are configurable, whether the keg/container itself is returnable/deposit-bearing, and which employee records opening/finish. |
| KEG-02 | Keg dispense and variance. SRS FR-KEG-002 through 007 requires opening/finish, exact configured serving deductions, known wastage and separate unaccounted volume. | Record one idempotent stock movement per served keg line. A KegMovement should reference that movement as detail, not create a second quantity deduction. On finish, record known wastage separately and calculate unexplained variance without classifying it as theft or spillage. | Confirm empty-keg confirmation, handling of remaining/returned volume, whether a manager reviews variance, and the comparison/benchmarking policy. Never require an invented exact wastage amount. |

## 3. Current model relationships

```text
StockLocation (seeded Bar) 1 ── * StockItem 1 ── * StockMovement
User 1 ── * StockItem.created_by
User 1 ── * StockMovement.actor / verified_by
AccountAuditEvent ── actor FK; stock IDs are audit JSON metadata, not FKs

ProductCategory 1 ── * Product 1 ── * ProductSellingOption
ProductSellingOption 1 ── * SellingPriceHistory

No Product-to-StockItem FK, Supplier, or SupplierProduct.
```

The current `StockItem` owns `code`, `name` and `base_unit`, plus its location and
creator. `quantity_on_hand` is derived from movement deltas; the model has no WAC
field or Product FK. The current inventory migration history is
`inventory.0001_initial` and `inventory.0002_stockmovement_inventory_stockmovement_one_opening_per_item`.

## 4. Recommended target relationships

```text
ProductCategory 1 ── * Product 1 ── * ProductSellingOption
Product 1 ── 0..* StockItem * ── 1 StockLocation
StockItem 1 ── * StockMovement
ProductSellingOption.stock_quantity is Decimal in the matching StockItem base unit

Supplier 1 ── * SupplierProduct * ── 1 Product
SupplierProduct 1 ── * SupplierPackaging 1 ── * SupplierPriceHistory
Supplier 1 ── * Delivery 1 ── * DeliveryLine ── SupplierPackaging
DeliveryLine 1 ── 1 StockMovement when received

StockItem 1 ── * Keg 1 ── * KegSession 1 ── * KegMovement ── StockMovement
```

`ProductSellingOption` resolves to the StockItem for the active stock location
through its Product; the configured option quantity is expressed in that
StockItem's base unit. The one-location configuration makes the initial resolution
unambiguous. A future multi-component recipe requires an explicit owner-approved
component model.

## 5. Historical data, deactivation and migration impact

- Preserve the existing catalogue and inventory migration files; do not rewrite
  or reset migration history. The current task reports the catalogue and
  inventory migrations applied; this register does not independently verify the
  live database.
- After the product identity, stock-unit and cardinality decisions are approved,
  add the Product FK and `(product, location)` uniqueness through an additive
  Inventory migration, with an explicit data-preserving map.
- The existing StockItem `code` and `name` overlap future Product identity. Decide
  their canonical ownership before migration. If moving them to Product, map
  explicitly and preserve values; do not fuzzy-match names or discard codes.
  Remove/repurpose the old fields only in a later migration after mapped data is
  verified. Do not assume the stock-item table is empty in every deployment;
  where rows exist, require an explicit mapping before enforcing the relationship.
- Product and supplier deactivation must be status changes, not deletion. Foreign
  keys from stock, movement, supplier, delivery and sales history should protect
  referenced records. Completed delivery lines retain snapshots of product and
  supplier descriptions, package/conversion and costs.
- The SRS requires one initial Bar stock location and allows future locations; the
  TDD agrees. The existing Bar seed is consistent with both. Keep location-specific
  balances/WAC on StockItem.

## 6. Source inconsistencies and gaps

- **SupplierProduct gap:** SRS FR-SUP-001 calls for products supplied and purchase
  prices. TDD §3.7 lists Supplier, SupplierInvoice and SupplierPayment but no
  SupplierProduct join; TDD §3.5 DeliveryLine lacks an explicit supplier-product
  relationship. This is an omitted relationship, not an explicit SRS/TDD conflict.
- **Identity gap:** TDD describes StockItem as having a Product relationship, but
  the current foundation instead stores `code` and `name` directly. Catalogue
  integration needs an additive, data-preserving migration.
- **Unit ownership gap:** TDD puts `unit` on Product and the current foundation
  puts `base_unit` on StockItem. Define StockItem's unit as the canonical
  inventory unit; avoid two independently editable stock units.
- **Deduction timing:** TDD §4.2 proposes served/consumed confirmation; the SRS
  does not specify that event. Owner approval is required.
- **Location wording:** SRS FR-STOCK-001 says one initial Bar location and future
  multiple locations; this agrees with the TDD. The earlier
  `PHASE3_INVENTORY_PLAN.md` statement that the SRS mentions multiple locations
  was inaccurate and has been corrected.
- **History:** SRS FR-PROD-009 explicitly protects prices on existing unpaid bills.
  The TDD's price snapshots agree; new price versions must not rewrite them.

## 7. Recommended implementation order after decisions

1. Record approved answers in `DECISION_LOG.md` and align the TDD without converting
   remaining proposals into approvals.
2. Implement the Catalog foundation: ProductCategory, Product, selling options,
   effective-dated selling-price history, activation/deactivation and permissions.
3. Add the Product–StockItem relationship through an additive migration; explicitly
   map existing StockItem codes/names and enforce one tracked StockItem per
   Product/location.
4. Implement Supplier and SupplierProduct relationships; defer supplier payment,
   credit-balance and financial reporting workflows to their authorized phase.
5. Add supplier purchase packages, conversion factors and purchase-price history.
6. Add delivery header/lines with immutable supplier/product/package/conversion/
   cost snapshots and idempotent receipt handling.
7. Implement weighted-average valuation atomically with accepted receipts before
   enabling receipt posting. Retain cost snapshots and test purchase/sale invariants.
8. Continue with daily counts and adjustment approvals, wastage/returns, stock
   handover, keg tracking, then low-stock thresholds/alerts.

## Owner response

For each `CAT-*`, `INV-*`, `SUP-*` and `KEG-*` row, record **Approve / Modify /
Defer**, the exact decision, reason, approver and date in the Decision Log. Do not
begin catalogue/stock relationship migrations or supplier implementation until
the prerequisite identity, unit and relationship decisions are recorded.
