"""
Cleaning, Quarantine, KPI Computation & Independent Verification Pipeline
Project #26: Supplier Delivery Performance Dashboard

Reads raw CSVs from data/, quarantines invalid records with explicit reasons,
computes OTIF, On-Time, In-Full, Delay Days, and Composite Supplier Score,
performs independent pure-Python (csv.DictReader) manual verification for 5 suppliers,
and exports cleaned CSVs, data_quality_report.txt, and Oracle insert_data.sql.
"""

import csv
import os
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd


def r2(val) -> float:
    """Standard half-up rounding to 2 decimal places (matches Oracle/SQL ROUND)."""
    return float(Decimal(str(float(val))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def parse_date_str(val: str):
    """Parse YYYY-MM-DD or YYYY/MM/DD strings safely; return None if blank/invalid."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() == "nan":
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def main() -> None:
    os.makedirs("output", exist_ok=True)

    suppliers = pd.read_csv("data/suppliers.csv")
    items = pd.read_csv("data/items.csv")
    raw_po = pd.read_csv("data/purchase_orders.csv", dtype={"order_date": str, "promised_date": str, "actual_delivery_date": str})

    report_lines = []
    report_lines.append("SUPPLIER DELIVERY PERFORMANCE - DATA QUALITY & AUDIT REPORT")
    report_lines.append("=" * 60)
    report_lines.append(f"Suppliers loaded: {len(suppliers)}")
    report_lines.append(f"Items loaded: {len(items)}")
    report_lines.append(f"Raw purchase order rows loaded: {len(raw_po)}")

    valid_supplier_ids = set(suppliers["supplier_id"].astype(int))
    valid_item_ids = set(items["item_id"].astype(int))

    # Track quarantined rows with explicit audit reasons (evaluate in deterministic priority)
    quarantine_records = []
    clean_rows = []
    seen_po_ids = set()

    dup_count = 0
    missing_date_count = 0
    before_order_count = 0
    bad_qty_count = 0
    orphan_fk_count = 0
    slash_date_normalized = 0

    for row in raw_po.to_dict(orient="records"):
        po_id = row.get("po_id")
        raw_od = "" if pd.isna(row.get("order_date")) else str(row.get("order_date")).strip()
        raw_pd = "" if pd.isna(row.get("promised_date")) else str(row.get("promised_date")).strip()
        raw_ad = "" if pd.isna(row.get("actual_delivery_date")) else str(row.get("actual_delivery_date")).strip()
        sid = row.get("supplier_id")
        iid = row.get("item_id")
        oqty = row.get("ordered_qty")
        rqty = row.get("received_qty")
        ucost = row.get("unit_cost")

        if "/" in raw_od:
            slash_date_normalized += 1

        od_dt = parse_date_str(raw_od)
        pd_dt = parse_date_str(raw_pd)
        ad_dt = parse_date_str(raw_ad)

        reason = None
        if pd.isna(po_id):
            reason = "Null PO ID"
        elif int(po_id) in seen_po_ids:
            reason = "Duplicate PO ID"
            dup_count += 1
        else:
            seen_po_ids.add(int(po_id))
            if ad_dt is None or od_dt is None or pd_dt is None:
                reason = "Missing Delivery Date"
                missing_date_count += 1
            elif int(sid) not in valid_supplier_ids or int(iid) not in valid_item_ids:
                reason = "Unknown Supplier or Item"
                orphan_fk_count += 1
            elif int(oqty) <= 0 or int(rqty) < 0 or int(rqty) > int(oqty):
                reason = "Invalid Quantity"
                bad_qty_count += 1
            elif ad_dt < od_dt:
                reason = "Delivery Before Order Date"
                before_order_count += 1

        if reason is not None:
            quarantine_records.append({
                "po_id": int(po_id) if pd.notna(po_id) else None,
                "order_date": od_dt.strftime("%Y-%m-%d") if od_dt else raw_od,
                "promised_date": pd_dt.strftime("%Y-%m-%d") if pd_dt else raw_pd,
                "actual_delivery_date": ad_dt.strftime("%Y-%m-%d") if ad_dt else "",
                "supplier_id": int(sid) if pd.notna(sid) else None,
                "item_id": int(iid) if pd.notna(iid) else None,
                "ordered_qty": int(oqty) if pd.notna(oqty) else None,
                "received_qty": int(rqty) if pd.notna(rqty) else None,
                "quarantine_reason": reason,
            })
            continue

        delay_days = (ad_dt - pd_dt).days
        is_early = 1 if delay_days < 0 else 0
        is_on_time = 1 if delay_days <= 0 else 0
        is_in_full = 1 if int(rqty) == int(oqty) else 0
        is_otif = 1 if (is_on_time == 1 and is_in_full == 1) else 0

        clean_rows.append({
            "po_id": int(po_id),
            "order_date": od_dt.strftime("%Y-%m-%d"),
            "promised_date": pd_dt.strftime("%Y-%m-%d"),
            "actual_delivery_date": ad_dt.strftime("%Y-%m-%d"),
            "supplier_id": int(sid),
            "item_id": int(iid),
            "ordered_qty": int(oqty),
            "received_qty": int(rqty),
            "unit_cost": round(float(ucost), 2),
            "po_value": round(int(oqty) * float(ucost), 2),
            "received_value": round(int(rqty) * float(ucost), 2),
            "delay_days": delay_days,
            "is_early": is_early,
            "is_on_time": is_on_time,
            "is_in_full": is_in_full,
            "is_otif": is_otif,
        })

    fact = pd.DataFrame(clean_rows).sort_values("po_id").reset_index(drop=True)
    quarantine = pd.DataFrame(quarantine_records).reset_index(drop=True)
    quarantine.insert(0, "audit_id", range(1, len(quarantine) + 1))

    early_count = int(fact["is_early"].sum())
    partial_count = int((fact["is_in_full"] == 0).sum())
    late_count = int((fact["is_on_time"] == 0).sum())

    report_lines.append(f"Date format strings normalized (YYYY/MM/DD -> YYYY-MM-DD): {slash_date_normalized}")
    report_lines.append(f"Duplicate PO IDs quarantined: {dup_count}")
    report_lines.append(f"Missing delivery dates quarantined: {missing_date_count}")
    report_lines.append(f"Deliveries dated before order date quarantined: {before_order_count}")
    report_lines.append(f"Invalid quantities quarantined: {bad_qty_count}")
    report_lines.append(f"Unknown supplier/item FKs quarantined: {orphan_fk_count}")
    report_lines.append(f"Total quarantined records: {len(quarantine)}")
    report_lines.append(f"Clean valid purchase orders retained: {len(fact)}")
    report_lines.append("-" * 60)
    report_lines.append(f"Valid early deliveries (delay_days < 0, counted On-Time): {early_count}")
    report_lines.append(f"Valid partial shipments (received_qty < ordered_qty): {partial_count}")
    report_lines.append(f"Valid late deliveries (delay_days > 0): {late_count}")

    # Supplier scorecard aggregation
    sup_agg = fact.groupby("supplier_id").agg(
        total_pos=("po_id", "count"),
        total_ordered_qty=("ordered_qty", "sum"),
        total_received_qty=("received_qty", "sum"),
        total_po_value=("po_value", "sum"),
        early_deliveries=("is_early", "sum"),
        on_time_pos=("is_on_time", "sum"),
        in_full_pos=("is_in_full", "sum"),
        otif_pos=("is_otif", "sum"),
        avg_delay_days=("delay_days", "mean"),
    ).reset_index()

    scorecard = suppliers.merge(sup_agg, on="supplier_id", how="left")
    scorecard["partial_shipments"] = scorecard["total_pos"] - scorecard["in_full_pos"]
    scorecard["on_time_rate_pct"] = (100.0 * scorecard["on_time_pos"] / scorecard["total_pos"]).map(r2)
    scorecard["in_full_rate_pct"] = (100.0 * scorecard["in_full_pos"] / scorecard["total_pos"]).map(r2)
    scorecard["otif_rate_pct"] = (100.0 * scorecard["otif_pos"] / scorecard["total_pos"]).map(r2)
    scorecard["avg_delay_days"] = scorecard["avg_delay_days"].map(r2)
    scorecard["timeliness_component"] = (100.0 - 10.0 * scorecard["avg_delay_days"].clip(lower=0)).clip(lower=0)
    scorecard["supplier_score"] = (
        0.50 * scorecard["otif_rate_pct"]
        + 0.30 * scorecard["on_time_rate_pct"]
        + 0.20 * scorecard["timeliness_component"]
    ).map(r2)
    scorecard = scorecard.drop(columns=["timeliness_component"])
    scorecard = scorecard.sort_values(["supplier_score", "otif_rate_pct"], ascending=[False, False]).reset_index(drop=True)
    scorecard["performance_rank"] = scorecard["supplier_score"].rank(ascending=False, method="min").astype(int)

    # Category summary
    fact_cat = fact.merge(items[["item_id", "category"]], on="item_id", how="left")
    cat_agg = fact_cat.groupby("category").agg(
        total_pos=("po_id", "count"),
        total_po_value=("po_value", "sum"),
        on_time_pos=("is_on_time", "sum"),
        in_full_pos=("is_in_full", "sum"),
        otif_pos=("is_otif", "sum"),
        avg_delay_days=("delay_days", "mean"),
    ).reset_index()
    cat_agg["on_time_rate_pct"] = (100.0 * cat_agg["on_time_pos"] / cat_agg["total_pos"]).map(r2)
    cat_agg["in_full_rate_pct"] = (100.0 * cat_agg["in_full_pos"] / cat_agg["total_pos"]).map(r2)
    cat_agg["otif_rate_pct"] = (100.0 * cat_agg["otif_pos"] / cat_agg["total_pos"]).map(r2)
    cat_agg["avg_delay_days"] = cat_agg["avg_delay_days"].map(r2)

    # Monthly trend
    fact["order_month"] = pd.to_datetime(fact["order_date"]).dt.strftime("%Y-%m")
    monthly = fact.groupby("order_month").agg(
        total_pos=("po_id", "count"),
        on_time_pos=("is_on_time", "sum"),
        in_full_pos=("is_in_full", "sum"),
        otif_pos=("is_otif", "sum"),
        late_pos=("is_on_time", lambda s: int((s == 0).sum())),
        avg_delay_days=("delay_days", "mean"),
        total_po_value=("po_value", "sum"),
    ).reset_index().sort_values("order_month")
    monthly["on_time_rate_pct"] = (100.0 * monthly["on_time_pos"] / monthly["total_pos"]).map(r2)
    monthly["otif_rate_pct"] = (100.0 * monthly["otif_pos"] / monthly["total_pos"]).map(r2)
    monthly["avg_delay_days"] = monthly["avg_delay_days"].map(r2)
    fact = fact.drop(columns=["order_month"])

    overall_on_time = r2(100.0 * fact["is_on_time"].sum() / len(fact))
    overall_in_full = r2(100.0 * fact["is_in_full"].sum() / len(fact))
    overall_otif = r2(100.0 * fact["is_otif"].sum() / len(fact))
    overall_delay = r2(float(fact["delay_days"].mean()))
    total_po_value = r2(float(fact["po_value"].sum()))

    report_lines.append(f"Overall On-Time Rate: {overall_on_time}%")
    report_lines.append(f"Overall In-Full Rate: {overall_in_full}%")
    report_lines.append(f"Overall OTIF Rate: {overall_otif}%")
    report_lines.append(f"Overall Avg Delay Days: {overall_delay}")
    report_lines.append(f"Total Clean PO Value: {total_po_value:,.2f}")

    # Export cleaned CSVs (4 Power BI tables + analytics summaries)
    suppliers.to_csv("output/suppliers_clean.csv", index=False)
    items.to_csv("output/items_clean.csv", index=False)
    fact.to_csv("output/purchase_orders_fact.csv", index=False)
    quarantine.to_csv("output/quarantine_deliveries.csv", index=False)
    scorecard.to_csv("output/supplier_scorecard.csv", index=False)
    cat_agg.to_csv("output/category_performance.csv", index=False)
    monthly.to_csv("output/monthly_delivery_trend.csv", index=False)

    # Independent pure-Python (csv.DictReader) manual verification for 5 suppliers
    # (Re-parses raw data/purchase_orders.csv independently without Pandas!)
    raw_valid_sups = set()
    with open("data/suppliers.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            raw_valid_sups.add(int(r["supplier_id"]))
    raw_valid_items = set()
    with open("data/items.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            raw_valid_items.add(int(r["item_id"]))

    manual_counts = defaultdict(lambda: {"pos": 0, "ot": 0, "inf": 0, "otif": 0})
    seen_manual = set()
    with open("data/purchase_orders.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid = int(r["po_id"])
            if pid in seen_manual:
                continue
            seen_manual.add(pid)
            od = parse_date_str(r["order_date"])
            pd_dt = parse_date_str(r["promised_date"])
            ad = parse_date_str(r["actual_delivery_date"])
            sid = int(r["supplier_id"])
            iid = int(r["item_id"])
            oq = int(r["ordered_qty"])
            rq = int(r["received_qty"])
            if ad is None or od is None or pd_dt is None:
                continue
            if sid not in raw_valid_sups or iid not in raw_valid_items:
                continue
            if oq <= 0 or rq < 0 or rq > oq or ad < od:
                continue
            delay = (ad - pd_dt).days
            ot = 1 if delay <= 0 else 0
            inf = 1 if rq == oq else 0
            otif = 1 if (ot == 1 and inf == 1) else 0
            manual_counts[sid]["pos"] += 1
            manual_counts[sid]["ot"] += ot
            manual_counts[sid]["inf"] += inf
            manual_counts[sid]["otif"] += otif

    sample_supplier_ids = [1, 3, 5, 8, 12]
    verif_rows = []
    for sid in sample_supplier_ids:
        m = manual_counts[sid]
        m_ot_pct = r2(100.0 * m["ot"] / m["pos"])
        m_otif_pct = r2(100.0 * m["otif"] / m["pos"])
        p_row = scorecard.loc[scorecard["supplier_id"] == sid].iloc[0]
        p_ot_pct = float(p_row["on_time_rate_pct"])
        p_otif_pct = float(p_row["otif_rate_pct"])
        passed = (
            m["pos"] == int(p_row["total_pos"])
            and m_ot_pct == p_ot_pct
            and m_otif_pct == p_otif_pct
        )
        verif_rows.append({
            "supplier_id": sid,
            "supplier_name": p_row["supplier_name"],
            "manual_pos": m["pos"],
            "pandas_pos": int(p_row["total_pos"]),
            "manual_on_time_pct": m_ot_pct,
            "pandas_on_time_pct": p_ot_pct,
            "manual_otif_pct": m_otif_pct,
            "pandas_otif_pct": p_otif_pct,
            "result": "PASS" if passed else "FAIL",
        })

    verif_df = pd.DataFrame(verif_rows)
    verif_df.to_csv("output/manual_verification.csv", index=False)

    with open("output/data_quality_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    # Export Oracle INSERT script
    def sql_q(v):
        if v is None or (isinstance(v, float) and pd.isna(v)) or str(v) == "":
            return "NULL"
        return "'" + str(v).replace("'", "''") + "'"

    def sql_d(v):
        if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == "":
            return "NULL"
        parsed = parse_date_str(str(v))
        if parsed is None:
            return "NULL"
        return f"DATE '{parsed.strftime('%Y-%m-%d')}'"

    def sql_n(v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return "NULL"
        return str(int(v)) if float(v).is_integer() else str(v)

    with open("output/insert_data.sql", "w", encoding="utf-8") as f:
        for r in suppliers.itertuples():
            f.write(
                f"INSERT INTO suppliers VALUES ({r.supplier_id}, {sql_q(r.supplier_name)}, "
                f"{sql_q(r.region)}, {sql_q(r.tier)}, {r.sla_lead_days});\n"
            )
        for r in items.itertuples():
            f.write(
                f"INSERT INTO items VALUES ({r.item_id}, {sql_q(r.item_name)}, "
                f"{sql_q(r.category)}, {r.unit_cost});\n"
            )
        for r in fact.itertuples():
            f.write(
                f"INSERT INTO purchase_orders VALUES ({r.po_id}, {sql_d(r.order_date)}, "
                f"{sql_d(r.promised_date)}, {sql_d(r.actual_delivery_date)}, {r.supplier_id}, "
                f"{r.item_id}, {r.ordered_qty}, {r.received_qty}, {r.unit_cost}, "
                f"{r.po_value}, {r.received_value}, {r.delay_days}, {r.is_early}, "
                f"{r.is_on_time}, {r.is_in_full}, {r.is_otif});\n"
            )
        for r in quarantine.itertuples():
            f.write(
                f"INSERT INTO quarantine_deliveries VALUES ({r.audit_id}, {sql_n(r.po_id)}, "
                f"{sql_q(r.order_date)}, {sql_q(r.promised_date)}, {sql_q(r.actual_delivery_date)}, "
                f"{sql_n(r.supplier_id)}, {sql_n(r.item_id)}, {sql_n(r.ordered_qty)}, "
                f"{sql_n(r.received_qty)}, {sql_q(r.quarantine_reason)});\n"
            )
        f.write("COMMIT;\n")

    print("\n".join(report_lines))
    print("\n--- SUPPLIER SCORECARD ---")
    print(scorecard[["performance_rank", "supplier_id", "supplier_name", "total_pos", "on_time_rate_pct", "in_full_rate_pct", "otif_rate_pct", "avg_delay_days", "supplier_score"]].to_string(index=False))
    print("\n--- MANUAL VERIFICATION ---")
    print(verif_df.to_string(index=False))


if __name__ == "__main__":
    main()
