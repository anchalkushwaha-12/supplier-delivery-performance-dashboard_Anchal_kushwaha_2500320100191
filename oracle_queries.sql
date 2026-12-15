-- Oracle SQL Views & Reconciliation Queries
-- Project #26: Supplier Delivery Performance Dashboard
-- Run after oracle_setup.sql and output/insert_data.sql

-- 1. Supplier Scorecard View with Composite Score & Window Ranking
CREATE OR REPLACE VIEW v_supplier_scorecard AS
WITH base AS (
    SELECT s.supplier_id,
           s.supplier_name,
           s.region,
           s.tier,
           s.sla_lead_days,
           COUNT(p.po_id) AS total_pos,
           SUM(p.ordered_qty) AS total_ordered_qty,
           SUM(p.received_qty) AS total_received_qty,
           ROUND(SUM(p.po_value), 2) AS total_po_value,
           SUM(p.is_early) AS early_deliveries,
           SUM(p.is_on_time) AS on_time_pos,
           SUM(p.is_in_full) AS in_full_pos,
           SUM(p.is_otif) AS otif_pos,
           SUM(CASE WHEN p.is_in_full = 0 THEN 1 ELSE 0 END) AS partial_shipments,
           ROUND(100.0 * SUM(p.is_on_time) / COUNT(p.po_id), 2) AS on_time_rate_pct,
           ROUND(100.0 * SUM(p.is_in_full) / COUNT(p.po_id), 2) AS in_full_rate_pct,
           ROUND(100.0 * SUM(p.is_otif) / COUNT(p.po_id), 2) AS otif_rate_pct,
           ROUND(AVG(p.delay_days), 2) AS avg_delay_days
    FROM suppliers s
    JOIN purchase_orders p ON p.supplier_id = s.supplier_id
    GROUP BY s.supplier_id, s.supplier_name, s.region, s.tier, s.sla_lead_days
),
scored AS (
    SELECT b.*,
           ROUND(
               0.50 * b.otif_rate_pct
               + 0.30 * b.on_time_rate_pct
               + 0.20 * GREATEST(0, 100.0 - 10.0 * GREATEST(0, b.avg_delay_days)),
               2
           ) AS supplier_score
    FROM base b
)
SELECT scored.*,
       RANK() OVER (ORDER BY supplier_score DESC, otif_rate_pct DESC) AS performance_rank,
       CASE
           WHEN supplier_score >= 85 THEN 'Tier A - Top Performer'
           WHEN supplier_score >= 70 THEN 'Tier B - Monitor'
           ELSE 'Tier C - Action Required'
       END AS rating_band
FROM scored;

-- 2. Category Performance View
CREATE OR REPLACE VIEW v_category_performance AS
SELECT i.category,
       COUNT(p.po_id) AS total_pos,
       ROUND(SUM(p.po_value), 2) AS total_po_value,
       SUM(p.is_on_time) AS on_time_pos,
       SUM(p.is_in_full) AS in_full_pos,
       SUM(p.is_otif) AS otif_pos,
       ROUND(100.0 * SUM(p.is_on_time) / COUNT(p.po_id), 2) AS on_time_rate_pct,
       ROUND(100.0 * SUM(p.is_in_full) / COUNT(p.po_id), 2) AS in_full_rate_pct,
       ROUND(100.0 * SUM(p.is_otif) / COUNT(p.po_id), 2) AS otif_rate_pct,
       ROUND(AVG(p.delay_days), 2) AS avg_delay_days
FROM items i
JOIN purchase_orders p ON p.item_id = i.item_id
GROUP BY i.category;

-- 3. Region Performance View
CREATE OR REPLACE VIEW v_region_performance AS
SELECT s.region,
       COUNT(p.po_id) AS total_pos,
       ROUND(SUM(p.po_value), 2) AS total_po_value,
       ROUND(100.0 * SUM(p.is_on_time) / COUNT(p.po_id), 2) AS on_time_rate_pct,
       ROUND(100.0 * SUM(p.is_in_full) / COUNT(p.po_id), 2) AS in_full_rate_pct,
       ROUND(100.0 * SUM(p.is_otif) / COUNT(p.po_id), 2) AS otif_rate_pct,
       ROUND(AVG(p.delay_days), 2) AS avg_delay_days
FROM suppliers s
JOIN purchase_orders p ON p.supplier_id = s.supplier_id
GROUP BY s.region;

-- 4. Monthly Delivery Trend View
CREATE OR REPLACE VIEW v_monthly_delivery_trend AS
SELECT TO_CHAR(TRUNC(order_date, 'MM'), 'YYYY-MM') AS order_month,
       COUNT(po_id) AS total_pos,
       SUM(is_on_time) AS on_time_pos,
       SUM(is_in_full) AS in_full_pos,
       SUM(is_otif) AS otif_pos,
       SUM(CASE WHEN is_on_time = 0 THEN 1 ELSE 0 END) AS late_pos,
       ROUND(100.0 * SUM(is_on_time) / COUNT(po_id), 2) AS on_time_rate_pct,
       ROUND(100.0 * SUM(is_otif) / COUNT(po_id), 2) AS otif_rate_pct,
       ROUND(AVG(delay_days), 2) AS avg_delay_days,
       ROUND(SUM(po_value), 2) AS total_po_value
FROM purchase_orders
GROUP BY TRUNC(order_date, 'MM');

-- 5. Quarantine Audit Summary View
CREATE OR REPLACE VIEW v_quarantine_summary AS
SELECT quarantine_reason,
       COUNT(*) AS record_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM quarantine_deliveries
GROUP BY quarantine_reason;

-- 6. Reconciliation Queries
-- Overall KPI Summary
SELECT COUNT(*) AS total_clean_pos,
       ROUND(SUM(po_value), 2) AS total_po_value,
       SUM(is_early) AS early_deliveries,
       SUM(CASE WHEN is_in_full = 0 THEN 1 ELSE 0 END) AS partial_shipments,
       ROUND(100.0 * SUM(is_on_time) / COUNT(*), 2) AS on_time_rate_pct,
       ROUND(100.0 * SUM(is_in_full) / COUNT(*), 2) AS in_full_rate_pct,
       ROUND(100.0 * SUM(is_otif) / COUNT(*), 2) AS otif_rate_pct,
       ROUND(AVG(delay_days), 2) AS avg_delay_days
FROM purchase_orders;

-- Sample 5-Supplier Verification Check
SELECT performance_rank,
       supplier_id,
       supplier_name,
       total_pos,
       on_time_rate_pct,
       in_full_rate_pct,
       otif_rate_pct,
       avg_delay_days,
       supplier_score,
       rating_band
FROM v_supplier_scorecard
WHERE supplier_id IN (1, 3, 5, 8, 12)
ORDER BY supplier_id;

-- Full Scorecard
SELECT * FROM v_supplier_scorecard ORDER BY performance_rank;

-- Quarantine Breakdown
SELECT * FROM v_quarantine_summary ORDER BY record_count DESC;
