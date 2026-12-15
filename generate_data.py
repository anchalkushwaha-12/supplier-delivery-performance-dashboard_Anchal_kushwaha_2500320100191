"""
Synthetic Purchase Order & Supplier Delivery Dataset Generator (seed=42)
Project #26: Supplier Delivery Performance Dashboard

Generates dimension tables (suppliers, items) and a realistic purchase_orders
fact table with deliberate data-quality edge cases matching all Key Test Cases:
  - Early deliveries (delivered before promised_date -> negative delay_days)
  - Missing delivery dates (blank actual_delivery_date)
  - Partial shipments (received_qty < ordered_qty)
  - Plus duplicate PO IDs, delivery before order date, invalid quantities,
    slash-formatted dates, and orphan supplier/item IDs.
"""

import os
import numpy as np
import pandas as pd


def main() -> None:
    os.makedirs("data", exist_ok=True)
    os.makedirs("output", exist_ok=True)

    rng = np.random.default_rng(42)

    # 1. Suppliers dimension (12 suppliers across 4 regions & 3 tiers)
    suppliers = pd.DataFrame({
        "supplier_id": range(1, 13),
        "supplier_name": [
            "Apex Components Ltd",
            "Bharat Precision Tools",
            "Crown Fasteners Co",
            "Delta Packaging Corp",
            "Everest Electronics",
            "Falcon Logistics Supply",
            "Global Steel Works",
            "Horizon Polymers",
            "Indus Bearings Pvt",
            "Jupiter Cables Ltd",
            "Keystone Alloys",
            "Metro Valves Inc",
        ],
        "region": [
            "West", "North", "South", "East",
            "South", "North", "East", "West",
            "West", "North", "East", "South",
        ],
        "tier": [
            "Strategic", "Preferred", "Standard", "Standard",
            "Strategic", "Preferred", "Preferred", "Standard",
            "Strategic", "Preferred", "Standard", "Preferred",
        ],
        "sla_lead_days": [5, 7, 10, 8, 6, 7, 12, 9, 5, 8, 11, 7],
    })

    # Per-supplier behavioral parameters: (late_prob, partial_prob, early_prob, mean_late_days)
    supplier_profiles = {
        1:  (0.06, 0.03, 0.30, 2.0),   # Apex Components (top tier)
        2:  (0.14, 0.06, 0.22, 3.2),   # Bharat Precision
        3:  (0.32, 0.16, 0.10, 5.8),   # Crown Fasteners (struggling)
        4:  (0.28, 0.14, 0.12, 5.0),   # Delta Packaging (struggling)
        5:  (0.09, 0.04, 0.28, 2.4),   # Everest Electronics (strong)
        6:  (0.18, 0.08, 0.18, 3.8),   # Falcon Logistics
        7:  (0.22, 0.11, 0.15, 4.4),   # Global Steel
        8:  (0.36, 0.19, 0.08, 6.5),   # Horizon Polymers (worst performer)
        9:  (0.08, 0.03, 0.32, 2.1),   # Indus Bearings (top tier)
        10: (0.16, 0.07, 0.20, 3.5),   # Jupiter Cables
        11: (0.26, 0.13, 0.12, 4.9),   # Keystone Alloys
        12: (0.12, 0.05, 0.24, 2.8),   # Metro Valves
    }

    # 2. Items dimension (20 items across 4 categories)
    items = pd.DataFrame({
        "item_id": range(1, 21),
        "item_name": [
            "CNC Shaft Assembly", "Hex Bolt Kit", "Ball Bearing 6205", "Hydraulic Valve", "Steel Flange",
            "PCB Controller", "Proximity Sensor", "Power Relay Module", "Servo Drive Unit", "Thermal Switch",
            "Corrugated Carton", "Stretch Film Roll", "Foam Insert Pack", "Pallet Strapping", "Anti-Static Bag",
            "Aluminum Ingot", "Copper Wire Spool", "ABS Resin Pellets", "Stainless Sheet", "Industrial Sealant",
        ],
        "category": (
            ["Mechanical"] * 5
            + ["Electronics"] * 5
            + ["Packaging"] * 5
            + ["Raw Materials"] * 5
        ),
        "unit_cost": [
            1850, 320, 640, 2450, 1120,
            3200, 1450, 780, 4800, 590,
            240, 410, 310, 280, 190,
            2900, 2150, 1380, 3650, 720,
        ],
    })

    # Map items to preferred supplier subsets so categories & regions interact naturally
    category_suppliers = {
        "Mechanical":    [1, 2, 3, 9, 12],
        "Electronics":   [1, 5, 6, 10, 12],
        "Packaging":     [4, 6, 8, 10, 11],
        "Raw Materials": [2, 7, 8, 9, 11],
    }

    # 3. Generate 4,800 base purchase orders across 2025
    n_orders = 4800
    base_start = pd.Timestamp("2025-01-01")
    order_offsets = rng.integers(0, 365, size=n_orders)
    order_dates = [base_start + pd.Timedelta(days=int(d)) for d in order_offsets]

    item_ids = rng.integers(1, 21, size=n_orders)
    item_cat_map = dict(zip(items["item_id"], items["category"]))
    item_cost_map = dict(zip(items["item_id"], items["unit_cost"]))
    sla_map = dict(zip(suppliers["supplier_id"], suppliers["sla_lead_days"]))

    rows = []
    for idx in range(n_orders):
        po_id = 50001 + idx
        od = order_dates[idx]
        iid = int(item_ids[idx])
        cat = item_cat_map[iid]
        sid = int(rng.choice(category_suppliers[cat]))
        sla = sla_map[sid]
        promised = od + pd.Timedelta(days=sla)

        late_p, partial_p, early_p, mean_late = supplier_profiles[sid]
        # Seasonal pressure: monsoon (Jul-Aug) & year-end peak (Nov-Dec) raise late risk
        month = od.month
        seasonal_bump = 0.08 if month in (7, 8, 11, 12) else 0.0
        eff_late_p = min(0.65, late_p + seasonal_bump)

        roll = rng.random()
        if roll < eff_late_p:
            delay = int(rng.integers(1, max(3, int(round(mean_late * 2.2))) + 1))
        elif roll < eff_late_p + early_p:
            # Early delivery test case: 1 to min(4, sla-1) days early
            max_early = max(1, min(4, sla - 1))
            delay = -int(rng.integers(1, max_early + 1))
        else:
            delay = 0

        actual = promised + pd.Timedelta(days=delay)

        ordered_qty = int(rng.choice([10, 20, 25, 50, 75, 100, 150], p=[0.18, 0.22, 0.16, 0.20, 0.10, 0.09, 0.05]))
        if rng.random() < partial_p:
            # Partial shipment test case: strictly less than ordered_qty
            short_pct = rng.uniform(0.10, 0.45)
            received_qty = max(1, int(round(ordered_qty * (1.0 - short_pct))))
            if received_qty >= ordered_qty:
                received_qty = ordered_qty - 1
        else:
            received_qty = ordered_qty

        od_str = od.strftime("%Y/%m/%d") if idx % 240 == 0 else od.strftime("%Y-%m-%d")
        rows.append({
            "po_id": po_id,
            "order_date": od_str,
            "promised_date": promised.strftime("%Y-%m-%d"),
            "actual_delivery_date": actual.strftime("%Y-%m-%d"),
            "supplier_id": sid,
            "item_id": iid,
            "ordered_qty": ordered_qty,
            "received_qty": received_qty,
            "unit_cost": float(item_cost_map[iid]),
        })

    po_df = pd.DataFrame(rows)

    # 4. Inject deliberate data-quality edge cases for Quarantine / Audit testing
    # 4a. Missing delivery dates (42 rows)
    missing_idx = rng.choice(po_df.index, size=42, replace=False)
    po_df.loc[missing_idx, "actual_delivery_date"] = ""

    # 4b. Delivery before order date (18 rows from remaining clean indices)
    rem_idx = po_df.index.difference(missing_idx)
    early_err_idx = rng.choice(rem_idx, size=18, replace=False)
    for i in early_err_idx:
        od_ts = pd.to_datetime(po_df.loc[i, "order_date"])
        po_df.loc[i, "actual_delivery_date"] = (od_ts - pd.Timedelta(days=int(rng.integers(2, 6)))).strftime("%Y-%m-%d")

    # 4c. Invalid quantities: negative received_qty or zero ordered_qty (16 rows)
    rem_idx2 = rem_idx.difference(early_err_idx)
    bad_qty_idx = rng.choice(rem_idx2, size=16, replace=False)
    for pos, i in enumerate(bad_qty_idx):
        if pos % 2 == 0:
            po_df.loc[i, "ordered_qty"] = 0
        else:
            po_df.loc[i, "received_qty"] = -int(rng.integers(1, 10))

    # 4d. Unknown / orphan supplier_id or item_id (16 rows)
    rem_idx3 = rem_idx2.difference(bad_qty_idx)
    orphan_idx = rng.choice(rem_idx3, size=16, replace=False)
    for pos, i in enumerate(orphan_idx):
        if pos % 2 == 0:
            po_df.loc[i, "supplier_id"] = 99
        else:
            po_df.loc[i, "item_id"] = 999

    # 4e. Duplicate PO ID rows (28 rows cloned from clean rows)
    clean_pool = rem_idx3.difference(orphan_idx)
    dup_rows = po_df.loc[rng.choice(clean_pool, size=28, replace=False)].copy()
    po_df = pd.concat([po_df, dup_rows], ignore_index=True)

    # Shuffle deterministically
    po_df = po_df.sample(frac=1.0, random_state=42).reset_index(drop=True)

    suppliers.to_csv("data/suppliers.csv", index=False)
    items.to_csv("data/items.csv", index=False)
    po_df.to_csv("data/purchase_orders.csv", index=False)

    print(f"Generated data/suppliers.csv: {len(suppliers)} rows")
    print(f"Generated data/items.csv: {len(items)} rows")
    print(f"Generated data/purchase_orders.csv: {len(po_df)} rows (including deliberate edge cases)")


if __name__ == "__main__":
    main()
