"""
Dashboard Preview Visual Generator
Project #26: Supplier Delivery Performance Dashboard

Renders 3 publication-grade Matplotlib dashboard preview PNGs in output/charts/:
  1. 01_overview_dashboard.png
  2. 02_drilldown_insights.png
  3. 03_data_quality_audit.png
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

plt.rcParams["text.parse_math"] = False
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8

NAVY = "#1E3A5F"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
BORDER = "#E2E8F0"


def draw_kpi_card(ax, title, value, subtitle, accent=NAVY):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box = FancyBboxPatch(
        (0.02, 0.05), 0.96, 0.90,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=CARD_BG, edgecolor=BORDER, linewidth=1.2
    )
    ax.add_patch(box)
    bar = FancyBboxPatch(
        (0.02, 0.05), 0.03, 0.90,
        boxstyle="round,pad=0.0,rounding_size=0.02",
        facecolor=accent, edgecolor="none"
    )
    ax.add_patch(bar)
    ax.text(0.10, 0.74, title, fontsize=9.5, fontweight="bold", color=SLATE, va="center")
    ax.text(0.10, 0.43, value, fontsize=17, fontweight="bold", color=NAVY, va="center")
    ax.text(0.10, 0.17, subtitle, fontsize=8.5, color="#64748B", va="center")


def build_overview(fact, suppliers, scorecard, cat_df, monthly_df, quarantine):
    fig = plt.figure(figsize=(16.5, 9.8), facecolor=LIGHT_BG, dpi=150)

    # Top KPI row spans full width nicely
    gs_kpi = gridspec.GridSpec(
        1, 6, figure=fig,
        wspace=0.22, left=0.04, right=0.97, top=0.89, bottom=0.74
    )
    # Main chart area gives generous left margin for supplier names & wide wspace
    gs_main = gridspec.GridSpec(
        2, 2, figure=fig,
        width_ratios=[1.12, 1.0],
        hspace=0.42, wspace=0.26,
        left=0.145, right=0.97, top=0.68, bottom=0.07
    )

    fig.text(
        0.04, 0.955,
        "Supplier Delivery Performance Dashboard — Executive Overview",
        fontsize=18, fontweight="bold", color=NAVY
    )
    fig.text(
        0.04, 0.922,
        "Clean Purchase Orders (n = 4,708) | FY 2025 | 12 Suppliers | 20 Items | 4 Categories",
        fontsize=10.5, color=SLATE
    )

    total_pos = len(fact)
    on_time_pct = 100.0 * fact["is_on_time"].mean()
    in_full_pct = 100.0 * fact["is_in_full"].mean()
    otif_pct = 100.0 * fact["is_otif"].mean()
    avg_delay = fact["delay_days"].mean()
    total_val_cr = fact["po_value"].sum() / 1e7

    kpis = [
        ("Clean Purchase Orders", f"{total_pos:,}", "From 4,828 raw rows", NAVY),
        ("On-Time Rate", f"{on_time_pct:.2f}%", "Includes 975 early deliveries", BLUE),
        ("In-Full Rate", f"{in_full_pct:.2f}%", "398 partial shipments", TEAL),
        ("OTIF Rate", f"{otif_pct:.2f}%", "On-Time & In-Full combined", AMBER),
        ("Avg Delay Days", f"{avg_delay:.2f} d", "Negative = delivered early", "#6366F1"),
        ("Clean PO Value", f"Rs. {total_val_cr:.2f} Cr", f"{len(quarantine)} rows quarantined", RED),
    ]
    for i, (t, v, s, c) in enumerate(kpis):
        ax_k = fig.add_subplot(gs_kpi[0, i])
        draw_kpi_card(ax_k, t, v, s, c)

    # Chart 1: Supplier Ranking by Composite Score (left, spans both rows)
    ax1 = fig.add_subplot(gs_main[:, 0])
    sc_plot = scorecard.sort_values("supplier_score", ascending=True)
    colors = [
        TEAL if s >= 85 else (BLUE if s >= 70 else RED)
        for s in sc_plot["supplier_score"]
    ]
    bars = ax1.barh(sc_plot["supplier_name"], sc_plot["supplier_score"], color=colors, height=0.66)
    ax1.set_xlim(0, 125)
    ax1.set_ylim(-0.7, 12.1)
    ax1.axvline(85, color=TEAL, linestyle="--", linewidth=1.0, alpha=0.7)
    ax1.axvline(70, color=AMBER, linestyle="--", linewidth=1.0, alpha=0.7)
    ax1.text(85.8, 11.65, "Tier A (85)", fontsize=8.2, color=TEAL, fontweight="bold")
    ax1.text(70.8, 11.65, "Tier B (70)", fontsize=8.2, color=AMBER, fontweight="bold")
    for bar, (_, row) in zip(bars, sc_plot.iterrows()):
        ax1.text(
            bar.get_width() + 1.2, bar.get_y() + bar.get_height() / 2,
            f"{row['supplier_score']:.2f} (OTIF {row['otif_rate_pct']:.1f}%)",
            va="center", fontsize=8.3, color=NAVY, fontweight="bold"
        )
    ax1.tick_params(axis="y", labelsize=9.2)
    ax1.set_title("Supplier Performance Ranking (Composite Score 0-100)", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax1.set_xlabel("Composite Score = 50% OTIF + 30% On-Time + 20% Timeliness", fontsize=9.2, color=SLATE)
    ax1.grid(axis="x", linestyle=":", alpha=0.5)
    ax1.set_facecolor(CARD_BG)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Chart 2: OTIF, On-Time & In-Full by Category (top right)
    ax2 = fig.add_subplot(gs_main[0, 1])
    cat_plot = cat_df.sort_values("otif_rate_pct", ascending=False)
    x = np.arange(len(cat_plot))
    w = 0.26
    b1 = ax2.bar(x - w, cat_plot["on_time_rate_pct"], width=w, label="On-Time %", color=BLUE)
    b2 = ax2.bar(x, cat_plot["in_full_rate_pct"], width=w, label="In-Full %", color=TEAL)
    b3 = ax2.bar(x + w, cat_plot["otif_rate_pct"], width=w, label="OTIF %", color=AMBER)
    for grp in (b1, b2, b3):
        for b in grp:
            ax2.text(
                b.get_x() + b.get_width() / 2, b.get_height() + 1.2,
                f"{b.get_height():.1f}", ha="center", va="bottom", fontsize=7.5, color=NAVY
            )
    ax2.set_xticks(x)
    ax2.set_xticklabels(cat_plot["category"], fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Rate (%)", fontsize=9.5, color=SLATE)
    ax2.set_title("Delivery Reliability by Item Category", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax2.legend(loc="upper right", frameon=True, fontsize=8.5, ncol=3)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.set_facecolor(CARD_BG)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    # Chart 3: Monthly OTIF & On-Time Trend (bottom right)
    ax3 = fig.add_subplot(gs_main[1, 1])
    months = monthly_df["order_month"].tolist()
    short_m = [m[5:] + "-25" for m in months]
    ax3.plot(short_m, monthly_df["on_time_rate_pct"], marker="o", linewidth=2.2, color=BLUE, label="On-Time Rate %")
    ax3.plot(short_m, monthly_df["otif_rate_pct"], marker="s", linewidth=2.2, color=AMBER, label="OTIF Rate %")
    ax3.fill_between(range(len(short_m)), monthly_df["otif_rate_pct"], alpha=0.10, color=AMBER)
    for idx, val in enumerate(monthly_df["otif_rate_pct"]):
        offset = -11 if idx in (6, 10) else 7
        ax3.annotate(
            f"{val:.1f}%", (idx, val),
            textcoords="offset points", xytext=(0, offset),
            ha="center", fontsize=7.5, color=NAVY, fontweight="bold"
        )
    ax3.set_ylim(55, 95)
    ax3.set_ylabel("Rate (%)", fontsize=9.5, color=SLATE)
    ax3.set_title("Monthly Delivery Trend (Monsoon Jul & Peak Nov Dips)", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax3.tick_params(axis="x", labelsize=8.5, rotation=25)
    ax3.legend(loc="upper right", frameon=True, fontsize=8.5)
    ax3.grid(True, linestyle=":", alpha=0.5)
    ax3.set_facecolor(CARD_BG)
    ax3.spines["top"].set_visible(False)
    ax3.spines["right"].set_visible(False)

    fig.savefig("output/charts/01_overview_dashboard.png", dpi=150)
    plt.close(fig)


def build_drilldown(fact, suppliers, scorecard):
    fig = plt.figure(figsize=(16.5, 9.6), facecolor=LIGHT_BG, dpi=150)
    gs_top = gridspec.GridSpec(
        1, 2, figure=fig,
        wspace=0.24, left=0.06, right=0.97, top=0.87, bottom=0.52
    )
    gs_bot = gridspec.GridSpec(
        1, 1, figure=fig,
        left=0.145, right=0.97, top=0.43, bottom=0.09
    )

    fig.text(
        0.04, 0.945,
        "Supplier Drill-Down & Regional Performance Insights",
        fontsize=18, fontweight="bold", color=NAVY
    )
    fig.text(
        0.04, 0.912,
        "Delay vs OTIF Risk Quadrant | Regional Comparison | Early, On-Time, Partial & Late Breakdown",
        fontsize=10.5, color=SLATE
    )

    # Panel 1 (top-left): Scatter Plot — Avg Delay Days vs OTIF Rate %, sized by PO Value, colored by Region
    ax1 = fig.add_subplot(gs_top[0, 0])
    reg_colors = {"West": BLUE, "North": TEAL, "South": "#7C3AED", "East": RED}
    for reg, grp in scorecard.groupby("region"):
        sizes = (grp["total_po_value"] / grp["total_po_value"].max()) * 360 + 90
        ax1.scatter(
            grp["avg_delay_days"], grp["otif_rate_pct"],
            s=sizes, c=reg_colors[reg], alpha=0.82, edgecolors=NAVY, linewidth=0.9
        )

    # Carefully placed non-overlapping offsets for all 12 suppliers
    offsets = {
        5:  (9, 6),       # Everest Elec (90.0%)
        1:  (-82, -18),   # Apex Comp (89.0%)
        9:  (10, 6),      # Indus Bear (83.7%)
        12: (-95, -14),   # Metro Valv (81.5%)
        2:  (10, 6),      # Bharat Prec (81.4%)
        10: (10, 4),      # Jupiter Cabl (77.3%)
        6:  (10, -10),    # Falcon Logi (72.9%)
        7:  (-12, 11),    # Global Stee (67.1%)
        4:  (-95, -4),    # Delta Pack (61.2%)
        11: (10, 6),      # Keystone Allo (59.4%)
        3:  (10, -10),    # Crown Fast (58.0%)
        8:  (-102, -2),   # Horizon Poly (52.7%)
    }
    for _, r in scorecard.iterrows():
        sid = int(r["supplier_id"])
        short_name = r["supplier_name"].split()[0] + " " + r["supplier_name"].split()[1][:4]
        dx, dy = offsets.get(sid, (6, 6))
        ax1.annotate(
            f"{short_name} ({r['otif_rate_pct']:.1f}%)",
            (r["avg_delay_days"], r["otif_rate_pct"]),
            textcoords="offset points", xytext=(dx, dy),
            fontsize=8.0, color=NAVY, fontweight="bold"
        )

    ax1.axvline(0.5, color="#94A3B8", linestyle="--", linewidth=1.0)
    ax1.axhline(75.0, color="#94A3B8", linestyle="--", linewidth=1.0)
    ax1.set_xlim(-1.80, 3.0)
    ax1.set_ylim(47, 96)
    ax1.set_title("Risk Matrix: Avg Delay Days vs OTIF % (Bubble = PO Value)", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax1.set_xlabel("Average Delay Days (Negative = Early Delivery)", fontsize=9.5, color=SLATE)
    ax1.set_ylabel("OTIF Rate (%)", fontsize=9.5, color=SLATE)
    legend_handles = [
        Line2D([0], [0], marker="o", color="w", label=reg, markerfacecolor=col, markeredgecolor=NAVY, markersize=8.5)
        for reg, col in reg_colors.items()
    ]
    ax1.legend(handles=legend_handles, title="Region", loc="lower left", frameon=True, fontsize=8.5, title_fontsize=8.5, ncol=2)
    ax1.grid(True, linestyle=":", alpha=0.5)
    ax1.set_facecolor(CARD_BG)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel 2 (top-right): Regional OTIF, On-Time & In-Full Comparison
    ax2 = fig.add_subplot(gs_top[0, 1])
    merged = fact.merge(suppliers[["supplier_id", "region"]], on="supplier_id", how="left")
    reg_df = merged.groupby("region").agg(
        total_pos=("po_id", "count"),
        on_time_pct=("is_on_time", lambda s: 100.0 * s.mean()),
        in_full_pct=("is_in_full", lambda s: 100.0 * s.mean()),
        otif_pct=("is_otif", lambda s: 100.0 * s.mean()),
        avg_delay=("delay_days", "mean"),
    ).reset_index().sort_values("otif_pct", ascending=False)

    xr = np.arange(len(reg_df))
    w = 0.25
    b1 = ax2.bar(xr - w, reg_df["on_time_pct"], width=w, color=BLUE, label="On-Time %")
    b2 = ax2.bar(xr, reg_df["in_full_pct"], width=w, color=TEAL, label="In-Full %")
    b3 = ax2.bar(xr + w, reg_df["otif_pct"], width=w, color=AMBER, label="OTIF %")
    for grp in (b1, b2, b3):
        for b in grp:
            ax2.text(
                b.get_x() + b.get_width() / 2, b.get_height() + 1.2,
                f"{b.get_height():.1f}", ha="center", va="bottom", fontsize=8, color=NAVY
            )
    ax2.set_xticks(xr)
    ax2.set_xticklabels([f"{r['region']}\n(n={int(r['total_pos'])})" for _, r in reg_df.iterrows()], fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Rate (%)", fontsize=9.5, color=SLATE)
    ax2.set_title("Regional Reliability Gap (East Trails by ~15 pp OTIF)", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax2.legend(loc="upper right", frameon=True, fontsize=8.5, ncol=3)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.set_facecolor(CARD_BG)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    # Panel 3 (bottom, full width): Supplier Delivery Outcome Composition (100% stacked horizontal bar)
    ax3 = fig.add_subplot(gs_bot[0, 0])
    sc_comp = scorecard.sort_values("otif_rate_pct", ascending=True).copy()
    # Compute mutually exclusive breakdown: OTIF, Late-Full, OnTime-Partial, Late-Partial
    comp_rows = []
    for _, sr in sc_comp.iterrows():
        sub = fact[fact["supplier_id"] == sr["supplier_id"]]
        n = len(sub)
        otif_p = 100.0 * ((sub["is_on_time"] == 1) & (sub["is_in_full"] == 1)).sum() / n
        late_full_p = 100.0 * ((sub["is_on_time"] == 0) & (sub["is_in_full"] == 1)).sum() / n
        ot_part_p = 100.0 * ((sub["is_on_time"] == 1) & (sub["is_in_full"] == 0)).sum() / n
        late_part_p = 100.0 * ((sub["is_on_time"] == 0) & (sub["is_in_full"] == 0)).sum() / n
        comp_rows.append((sr["supplier_name"], otif_p, ot_part_p, late_full_p, late_part_p))

    names = [c[0] for c in comp_rows]
    v_otif = np.array([c[1] for c in comp_rows])
    v_otp = np.array([c[2] for c in comp_rows])
    v_lf = np.array([c[3] for c in comp_rows])
    v_lp = np.array([c[4] for c in comp_rows])

    ax3.barh(names, v_otif, color=TEAL, height=0.64, label="OTIF (On-Time & Full)")
    ax3.barh(names, v_otp, left=v_otif, color=AMBER, height=0.64, label="On-Time but Partial")
    ax3.barh(names, v_lf, left=v_otif + v_otp, color="#F97316", height=0.64, label="Late but Full")
    ax3.barh(names, v_lp, left=v_otif + v_otp + v_lf, color=RED, height=0.64, label="Late & Partial")

    for i, val in enumerate(v_otif):
        ax3.text(val / 2, i, f"{val:.1f}%", va="center", ha="center", fontsize=8, color="white", fontweight="bold")
    ax3.set_xlim(0, 100)
    ax3.set_xlabel("Share of Purchase Orders (%)", fontsize=9.5, color=SLATE)
    ax3.set_title("Order Fulfillment Composition by Supplier (Root Cause: Late vs Partial Shortages)", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax3.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4, frameon=True, fontsize=9)
    ax3.set_facecolor(CARD_BG)
    ax3.spines["top"].set_visible(False)
    ax3.spines["right"].set_visible(False)

    fig.savefig("output/charts/02_drilldown_insights.png", dpi=150)
    plt.close(fig)


def build_data_quality(fact, quarantine):
    fig = plt.figure(figsize=(16.5, 9.2), facecolor=LIGHT_BG, dpi=150)
    gs_kpi = gridspec.GridSpec(
        1, 5, figure=fig,
        wspace=0.22, left=0.04, right=0.97, top=0.88, bottom=0.72
    )
    gs_main = gridspec.GridSpec(
        1, 2, figure=fig,
        width_ratios=[1.0, 1.45],
        wspace=0.14, left=0.16, right=0.97, top=0.64, bottom=0.08
    )

    fig.text(
        0.04, 0.945,
        "Data Quality & Quarantine Audit — Edge Case Verification",
        fontsize=18, fontweight="bold", color=NAVY
    )
    fig.text(
        0.04, 0.912,
        "4,828 Raw Records -> 4,708 Clean POs + 120 Quarantined Anomalies | 100% Pure-Python & SQL Parity",
        fontsize=10.5, color=SLATE
    )

    kpis = [
        ("Raw PO Rows", "4,828", "Loaded from CSV", NAVY),
        ("Clean Valid POs", f"{len(fact):,}", "97.51% retention rate", TEAL),
        ("Quarantined Rows", f"{len(quarantine)}", "Isolated in audit table", RED),
        ("Early Deliveries", f"{int(fact['is_early'].sum()):,}", "delay_days < 0 (On-Time)", BLUE),
        ("Partial Shipments", f"{int((fact['is_in_full'] == 0).sum()):,}", "received_qty < ordered_qty", AMBER),
    ]
    for i, (t, v, s, c) in enumerate(kpis):
        ax_k = fig.add_subplot(gs_kpi[0, i])
        draw_kpi_card(ax_k, t, v, s, c)

    # Left: Quarantine Reason Breakdown
    ax1 = fig.add_subplot(gs_main[0, 0])
    q_counts = quarantine["quarantine_reason"].value_counts().sort_values(ascending=True)
    bars = ax1.barh(q_counts.index, q_counts.values, color=[AMBER, "#F97316", BLUE, "#7C3AED", RED], height=0.54)
    ax1.set_xlim(0, max(q_counts.values) * 1.32)
    ax1.tick_params(axis="y", labelsize=9.5)
    for b in bars:
        pct = 100.0 * b.get_width() / len(quarantine)
        ax1.text(
            b.get_width() + 0.8, b.get_y() + b.get_height() / 2,
            f"{int(b.get_width())} ({pct:.1f}%)", va="center", fontsize=9.3, fontweight="bold", color=NAVY
        )
    ax1.set_title("Quarantined Records by Reason (n = 120)", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax1.set_xlabel("Record Count", fontsize=9.5, color=SLATE)
    ax1.grid(axis="x", linestyle=":", alpha=0.5)
    ax1.set_facecolor(CARD_BG)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Test Case & Cleaning Rules Summary Table
    ax2 = fig.add_subplot(gs_main[0, 1])
    ax2.axis("off")
    ax2.set_title("Key Test Cases, Handling Rules & Audit Counts", fontsize=12, fontweight="bold", color=NAVY, loc="left", pad=10)

    table_data = [
        ["Test Case / Anomaly", "Rule Applied", "Count", "Disposition"],
        ["Early deliveries (delay < 0)", "Counted as On-Time (is_on_time=1)", "975", "Retained in Fact"],
        ["Partial shipments (recv < ord)", "Flagged is_in_full=0, is_otif=0", "398", "Retained in Fact"],
        ["YYYY/MM/DD date strings", "Parsed & normalized to YYYY-MM-DD", "20", "Normalized"],
        ["Missing delivery dates", "Cannot compute SLA delay safely", "42", "Quarantined"],
        ["Duplicate PO IDs", "Kept first row; dupes isolated", "28", "Quarantined"],
        ["Delivery before order date", "Impossible chronology (ad < od)", "18", "Quarantined"],
        ["Invalid quantities (<=0 / <0)", "Violates positive qty constraint", "16", "Quarantined"],
        ["Unknown supplier/item ID", "Fails FK check (99 / 999)", "16", "Quarantined"],
        ["5-supplier manual check", "csv.DictReader vs Pandas + SQL", "5 / 5", "100% PASS"],
    ]

    tbl = ax2.table(
        cellText=table_data[1:],
        colLabels=table_data[0],
        loc="center",
        cellLoc="left",
        colWidths=[0.32, 0.38, 0.12, 0.18],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9.0)
    tbl.scale(1.0, 1.85)

    for (row_idx, col_idx), cell in tbl.get_celld().items():
        cell.set_edgecolor(BORDER)
        if row_idx == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#F8FAFC" if row_idx % 2 == 0 else CARD_BG)
            cell.set_text_props(color=NAVY)
            if col_idx == 3:
                txt = cell.get_text().get_text()
                if txt == "Quarantined":
                    cell.set_text_props(color=RED, fontweight="bold")
                elif "PASS" in txt:
                    cell.set_text_props(color=TEAL, fontweight="bold")

    fig.savefig("output/charts/03_data_quality_audit.png", dpi=150)
    plt.close(fig)


def main() -> None:
    os.makedirs("output/charts", exist_ok=True)
    fact = pd.read_csv("output/purchase_orders_fact.csv")
    suppliers = pd.read_csv("output/suppliers_clean.csv")
    scorecard = pd.read_csv("output/supplier_scorecard.csv")
    cat_df = pd.read_csv("output/category_performance.csv")
    monthly_df = pd.read_csv("output/monthly_delivery_trend.csv")
    quarantine = pd.read_csv("output/quarantine_deliveries.csv")

    build_overview(fact, suppliers, scorecard, cat_df, monthly_df, quarantine)
    build_drilldown(fact, suppliers, scorecard)
    build_data_quality(fact, quarantine)
    print("Saved 3 dashboard preview charts to output/charts/")


if __name__ == "__main__":
    main()
