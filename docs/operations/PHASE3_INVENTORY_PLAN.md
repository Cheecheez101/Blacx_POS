# Phase 3 Inventory Plan

This sequence is incremental. Each module requires its own review, focused tests,
database migration review and completion report before the next module begins.
Before supplier-product work, complete the catalogue and StockItem relationship
decisions and implementation described in
`PHASE3_CATALOGUE_INVENTORY_OWNER_DECISIONS.md`.

## Proposed sequence and acceptance criteria

1. **Inventory foundation and stock movements** (current module)
   - Seed one initial `Bar` stock location.
   - Assign new stock items to an already configured location; do not create
     additional locations or infer product mappings during stock-item creation.
   - Give each stock item a non-empty code, name and base unit, unique within its location.
   - Record movements with a stable unique source ID, decimal quantity, actor, reason
     and optional unit-cost snapshot.
   - Commit stock-item creation and its audit event atomically.
   - Permit opening stock only as a positive, manager-verified movement; allow one
     opening movement per stock item.
   - Make opening-stock retries idempotent and reject a reused source ID with
     different data.
   - Commit the opening movement and audit event atomically; preserve movement
     history against update/delete.
   - Verify only Owner/Manager permissions can create stock items, verify opening
     stock or view the ledger.
   - No sale, delivery, return, adjustment, wastage or WAC update workflow is
     considered implemented by this foundation.

2. **Supplier register and supplier-product relationship** (after catalogue integration)
   - Create, view and deactivate suppliers without deleting historical references.
   - Prevent duplicate supplier identifiers and retain product-specific supplier
     references and purchase descriptions.

3. **Packaging, unit conversion and delivery receiving**
   - Configure packaging-to-base-unit conversions using decimal quantities.
   - Record delivery header and lines, invoice/reference, supplier, recorder,
     verifier, quantities and costs.
   - Reject duplicate delivery/source processing; post inventory movements only
     once a delivery is accepted and verified under configured policy.

4. **Weighted-average inventory costing**
   - Retain each delivery's purchase cost and calculate weighted average using
     accepted quantity and cost in one transaction.
   - Preserve sale/consumption cost snapshots and prove sale movements do not
     recalculate WAC.
   - Resolve the documented open accounting treatment for returns, wastage and
     complimentary consumption before implementing those cost effects.

5. **Daily physical counts, discrepancy reporting and adjustment approval**
   - Record one count per required product/location/day and retain counter,
     expected/count values and timestamp.
   - Require a reason and manager decision for discrepancies; only approved
     adjustments create a movement.
   - Audit approval/rejection and enforce the approved self-approval policy.

6. **Wastage, breakage and returns**
   - Require a reported reason and manager approval before wastage/breakage
     movements.
   - Restore stock only for approved, unopened, resalable returns; opened,
     consumed or defective items never automatically return to sellable stock.
   - Keep original bill, item, actor, reason and movement history linked.

7. **Stock handover**
   - Require separate outgoing and incoming bartender accounts to confirm the same
     handover and its counted quantities.
   - Preserve discrepancies as records; a handover itself does not mutate stock.

8. **Keg tracking**
   - Record keg identity, capacity, received/opened/empty lifecycle and serving
     volume.
   - Store known wastage separately from calculated unexplained variance; never
     label variance as theft or wastage automatically.

9. **Low-stock thresholds and alerts**
   - Configure a decimal threshold per stock item.
   - Generate an alert from available stock without changing the ledger, and avoid
     duplicate active alerts for the same threshold condition.

## Current module boundaries and open points

- The technical design separates catalogue products from inventory stock items,
  and catalogue models now exist for categories, products, selling options and
  price history. There is still no Product-to-StockItem foreign key: this
  foundation records stock-item code, name and base unit independently. Resolve
  the relationship and any mapping through
  `PHASE3_CATALOGUE_INVENTORY_OWNER_DECISIONS.md` before catalogue-stock
  integration or supplier-product implementation.
- SRS FR-STOCK-001 requires one initial Bar stock location and allows future
  locations. The TDD agrees. This implementation seeds one location and does not
  add location-management UI.
- The technical design's proposed point of stock deduction (served/consumed
  confirmation) is not recorded as an approved decision. This module does not
  connect stock movements to sales or decide deduction timing.
- The Decision Log leaves WAC/COGS treatment for eligible returns, wastage and
  complimentary consumption open. This foundation records opening cost snapshots
  but does not calculate WAC or COGS.
