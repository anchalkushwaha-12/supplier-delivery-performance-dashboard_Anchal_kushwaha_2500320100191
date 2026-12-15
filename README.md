# Project #26: Supplier Delivery Performance Dashboard

**Live Interactive Dashboard:** https://anchalkushwaha-12-supplier-delivery-performance-dash-app-jps3ca.streamlit.app/  
**GitHub Repository:** https://github.com/anchalkushwaha-12/supplier-delivery-performance-dashboard_Anchal_kushwaha_2500320100191

End-to-end supply chain & procurement analytics project built with **Python (Pandas)**, **Oracle SQL**, **Power BI**, and **Streamlit**, featuring synthetic star-schema data generation, automated anomaly quarantine, independent pure-Python (`csv.DictReader`) verification, SQL parity testing, dashboard preview charts, a 3-page PDF project report, and an HD demo walkthrough video.

---

## Problem Statement

Manufacturing and operations teams rely on timely, complete supplier deliveries to prevent line stoppages and excess safety stock. Without standardized **On-Time In-Full (OTIF)** tracking and data-hygiene controls, late shipments, partial order shortages, early-delivery edge cases, and corrupt PO records (missing delivery dates, duplicate POs, impossible dates, orphan IDs) distort supplier scorecards. This project builds a verified end-to-end analytics pipeline that quarantines bad records, scores all 12 suppliers transparently, and surfaces regional, categorical, and seasonal reliability bottlenecks.

---

## KPI Definitions & Supplier Score Formula

| KPI | Definition / Formula |
|---|---|
| **On-Time Rate %** | `COUNT(delay_days <= 0) / Total Clean POs * 100` (includes early deliveries where `delay_days < 0`) |
| **In-Full Rate %** | `COUNT(received_qty = ordered_qty) / Total Clean POs * 100` |
| **OTIF Rate %** | `COUNT(delay_days <= 0 AND received_qty = ordered_qty) / Total Clean POs * 100` |
| **Avg Delay Days** | `AVG(actual_delivery_date - promised_date)` in days (negative = delivered early) |
| **Composite Supplier Score (0–100)** | `0.50 * OTIF_Rate_% + 0.30 * On_Time_Rate_% + 0.20 * MAX(0, 100 - 10 * MAX(0, Avg_Delay_Days))` |
| **Quarantined Records** | Purchase order rows failing uniqueness, date completeness, chronology, quantity, or FK integrity |

---

## Star Schema & Audit ER Diagram

```mermaid
erDiagram
    SUPPLIERS ||--o{ PURCHASE_ORDERS : "fulfills"
    ITEMS ||--o{ PURCHASE_ORDERS : "ordered in"
    SUPPLIERS {
        number supplier_id PK
        varchar supplier_name
        varchar region
        varchar tier
        number sla_lead_days
    }
    ITEMS {
        number item_id PK
        varchar item_name
        varchar category
        number unit_cost
    }
    PURCHASE_ORDERS {
        number po_id PK
        date order_date
        date promised_date
        date actual_delivery_date
        number supplier_id FK
        number item_id FK
        number ordered_qty
        number received_qty
        number unit_cost
        number po_value
        number received_value
        number delay_days
        number is_early
        number is_on_time
        number is_in_full
        number is_otif
    }
    QUARANTINE_DELIVERIES {
        number audit_id PK
        number po_id
        varchar order_date
        varchar promised_date
        varchar actual_delivery_date
        number supplier_id
        number item_id
        number ordered_qty
        number received_qty
        varchar quarantine_reason
    }
```

---

## How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Generate reproducible synthetic data (`seed=42`):**
   ```bash
   python generate_data.py
   ```
3. **Clean, quarantine anomalies, compute KPIs & run manual verification:**
   ```bash
   python clean_analyze.py
   ```
   Outputs are written to `output/` (cleaned CSVs, `data_quality_report.txt`, `manual_verification.csv`, `insert_data.sql`).
4. **Render dashboard preview charts:**
   ```bash
   python generate_visuals.py
   ```
   Generates 3 PNGs in `output/charts/`.
5. **Load Oracle SQL scripts (in order):**
   - `oracle_setup.sql` (star-schema DDL + `quarantine_deliveries` audit table)
   - `output/insert_data.sql` (all verified clean rows + quarantined audit rows)
   - `oracle_queries.sql` (scorecard, category, region, monthly, quarantine views + reconciliation queries)
6. **Build the Power BI dashboard:**
   Follow [`PowerBI_Guide.md`](PowerBI_Guide.md) step by step and save as `Supplier_Delivery_Dashboard.pbix`.

---

## Cleaning Rules & Key Test Cases

| Test Case / Anomaly | Handling Rule | Verified Count / Outcome |
|---|---|---|
| **Early deliveries (`actual < promised`)** | Retained in fact table; negative `delay_days` counted as On-Time (`is_on_time = 1`) | **975** valid POs |
| **Partial shipments (`received < ordered`)** | Retained in fact table; flagged `is_in_full = 0` and `is_otif = 0` | **398** valid POs |
| **Slash-formatted dates (`YYYY/MM/DD`)** | Normalized to ISO `YYYY-MM-DD` | **20** rows normalized |
| **Missing delivery dates** | Quarantined (`Missing Delivery Date`) to avoid skewing SLA delay | **42** rows quarantined |
| **Duplicate `po_id` rows** | First occurrence retained; duplicates quarantined (`Duplicate PO ID`) | **28** rows quarantined |
| **Delivery before order date** | Chronologically impossible (`actual < order`); quarantined | **18** rows quarantined |
| **Invalid quantities (`<= 0` / `< 0`)** | Violates CHECK constraints; quarantined (`Invalid Quantity`) | **16** rows quarantined |
| **Unknown `supplier_id` / `item_id`** | Fails FK check (`99` / `999`); quarantined (`Unknown Supplier or Item`) | **16** rows quarantined |
| **Manual verification (5 suppliers)** | Independent `csv.DictReader` pure-Python calculation vs Pandas & SQL | **5 / 5 PASS** (`output/manual_verification.csv`) |

---

## Verified Results & Key Insights

- **Overall Portfolio (4,708 clean POs | Rs. 30.84 Cr value):**
  - **On-Time Rate:** `80.06%` | **In-Full Rate:** `91.55%` | **OTIF Rate:** `73.92%` | **Avg Delay:** `0.52 days`
  - **Data Hygiene:** `4,828` raw rows -> `4,708` clean POs (`97.51%`) + `120` quarantined records (`2.49%`).
- **Top & Bottom Suppliers:**
  - **#1 Everest Electronics** (`Score 92.49`, `OTIF 89.96%`, `Avg Delay -0.55d`) and **#2 Apex Components Ltd** (`Score 92.06`, `OTIF 89.03%`, `Avg Delay -0.70d`) deliver early on average with >96% In-Full reliability.
  - **#12 Horizon Polymers** (`Score 60.69`, `OTIF 52.67%`, `Avg Delay +2.50d`) and **#11 Crown Fasteners Co** (`Score 64.87`, `OTIF 58.04%`, `Avg Delay +1.92d`) drive disproportionate SLA breaches and partial shortages.
- **Regional Bottleneck:** **East** trails at `61.76%` OTIF (`1.48d` avg delay), roughly **14–16 percentage points** below **South (`78.03%`)**, **North (`77.12%`)**, and **West (`75.76%`)**.
- **Category & Seasonal Drivers:** **Packaging (`65.21%` OTIF)** and **Raw Materials (`70.90%` OTIF)** lag behind **Electronics (`80.81%`)** and **Mechanical (`78.68%`)**. Monthly OTIF dips sharply during monsoon **July (`67.58%`)** and peak-season **November (`68.93%`)**.

---

## Acceptance Criteria Check

| Acceptance Criteria | Verification Evidence | Status |
|---|---|---|
| On-Time-In-Full (OTIF) rate per supplier correct | Verified in `clean_analyze.py`, `v_supplier_scorecard`, SQLite parity check, and `manual_verification.csv` (5/5 PASS) | PASS |
| Supplier ranking with score definition documented | Formula documented above, in `README.md`, `oracle_queries.sql`, `PowerBI_Guide.md`, and `Project_Report.pdf` | PASS |
| Key test cases (early deliveries, missing delivery dates, partial shipments) handled | Explicit handling verified in `output/data_quality_report.txt` & `output/quarantine_deliveries.csv` | PASS |

---

## Deliverables Checklist

| Deliverable | File |
|---|---|
| Python pipeline & dependencies | `requirements.txt`, `generate_data.py`, `clean_analyze.py`, `generate_visuals.py` |
| Synthetic & cleaned datasets | `data/*.csv`, `output/*.csv`, `output/data_quality_report.txt`, `output/manual_verification.csv` |
| Oracle SQL scripts | `oracle_setup.sql`, `output/insert_data.sql`, `oracle_queries.sql` |
| Dashboard preview charts | `output/charts/01_overview_dashboard.png`, `02_drilldown_insights.png`, `03_data_quality_audit.png` |
| Power BI step-by-step guide | `PowerBI_Guide.md` |
| Project report & demo video | `Project_Report.pdf`, `demo_video.mp4` |
| Documentation & git ignore | `README.md`, `.gitignore` |
