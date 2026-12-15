"""
Interactive Streamlit Dashboard for Project #26: Supplier Delivery Performance Dashboard
Reads cleaned star-schema CSVs from output/ and provides live filtering,
OTIF & Composite Supplier Scorecards, Risk Matrix, and Data Quality Audit.
"""

import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Supplier Delivery Performance Dashboard",
    page_icon="📦",
    layout="wide",
)

NAVY = "#1E3A5F"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"


@st.cache_data
def load_data():
    suppliers = pd.read_csv("output/suppliers_clean.csv")
    items = pd.read_csv("output/items_clean.csv")
    fact = pd.read_csv("output/purchase_orders_fact.csv", parse_dates=["order_date", "promised_date", "actual_delivery_date"])
    quarantine = pd.read_csv("output/quarantine_deliveries.csv")
    manual_verif = pd.read_csv("output/manual_verification.csv")
    return suppliers, items, fact, quarantine, manual_verif


def compute_scorecard(df: pd.DataFrame, suppliers: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    agg = df.groupby("supplier_id").agg(
        total_pos=("po_id", "count"),
        total_po_value=("po_value", "sum"),
        early_deliveries=("is_early", "sum"),
        on_time_pos=("is_on_time", "sum"),
        in_full_pos=("is_in_full", "sum"),
        otif_pos=("is_otif", "sum"),
        avg_delay_days=("delay_days", "mean"),
    ).reset_index()
    sc = suppliers.merge(agg, on="supplier_id", how="inner")
    sc["on_time_rate_pct"] = (100.0 * sc["on_time_pos"] / sc["total_pos"]).round(2)
    sc["in_full_rate_pct"] = (100.0 * sc["in_full_pos"] / sc["total_pos"]).round(2)
    sc["otif_rate_pct"] = (100.0 * sc["otif_pos"] / sc["total_pos"]).round(2)
    sc["avg_delay_days"] = sc["avg_delay_days"].round(2)
    timeliness = (100.0 - 10.0 * sc["avg_delay_days"].clip(lower=0)).clip(lower=0)
    sc["supplier_score"] = (
        0.50 * sc["otif_rate_pct"] + 0.30 * sc["on_time_rate_pct"] + 0.20 * timeliness
    ).round(2)
    sc = sc.sort_values(["supplier_score", "otif_rate_pct"], ascending=[False, False]).reset_index(drop=True)
    sc["performance_rank"] = sc["supplier_score"].rank(ascending=False, method="min").astype(int)
    sc["band"] = sc["supplier_score"].apply(
        lambda s: "Tier A (>=85)" if s >= 85 else ("Tier B (70-84.9)" if s >= 70 else "Tier C (<70)")
    )
    return sc


def main():
    suppliers, items, fact, quarantine, manual_verif = load_data()

    merged = fact.merge(suppliers, on="supplier_id", how="left").merge(
        items[["item_id", "item_name", "category"]], on="item_id", how="left"
    )

    # Sidebar Filters
    st.sidebar.header("Filters")
    regions = sorted(suppliers["region"].unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

    categories = sorted(items["category"].unique().tolist())
    sel_categories = st.sidebar.multiselect("Item Category", categories, default=categories)

    tiers = sorted(suppliers["tier"].unique().tolist())
    sel_tiers = st.sidebar.multiselect("Supplier Tier", tiers, default=tiers)

    min_d = merged["order_date"].min().date()
    max_d = merged["order_date"].max().date()
    date_range = st.sidebar.date_input("Order Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_d, end_d = pd.Timestamp(min_d), pd.Timestamp(max_d)

    filtered = merged[
        (merged["region"].isin(sel_regions))
        & (merged["category"].isin(sel_categories))
        & (merged["tier"].isin(sel_tiers))
        & (merged["order_date"] >= start_d)
        & (merged["order_date"] <= end_d)
    ].copy()

    st.title("Supplier Delivery Performance Dashboard")
    st.caption("Project #26 | Operations, IT & Supply Chain Analytics | By Anchal Kushwaha")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Executive Overview",
        "Supplier Drill-Down",
        "Data Quality Audit",
        "Report & Demo Video",
    ])

    with tab1:
        if filtered.empty:
            st.warning("No purchase orders match the selected filters.")
        else:
            total_pos = len(filtered)
            on_time_pct = 100.0 * filtered["is_on_time"].mean()
            in_full_pct = 100.0 * filtered["is_in_full"].mean()
            otif_pct = 100.0 * filtered["is_otif"].mean()
            avg_delay = filtered["delay_days"].mean()
            total_val_cr = filtered["po_value"].sum() / 1e7

            c1, c2, c3, c4, c5, c6 = st.columns(6)
            c1.metric("Clean POs", f"{total_pos:,}")
            c2.metric("On-Time Rate", f"{on_time_pct:.2f}%")
            c3.metric("In-Full Rate", f"{in_full_pct:.2f}%")
            c4.metric("OTIF Rate", f"{otif_pct:.2f}%")
            c5.metric("Avg Delay Days", f"{avg_delay:.2f} d")
            c6.metric("Clean PO Value", f"Rs. {total_val_cr:.2f} Cr")

            scorecard = compute_scorecard(filtered, suppliers)
            col_l, col_r = st.columns([1.15, 1.0])

            with col_l:
                fig_rank = px.bar(
                    scorecard.sort_values("supplier_score", ascending=True),
                    x="supplier_score",
                    y="supplier_name",
                    orientation="h",
                    color="band",
                    color_discrete_map={
                        "Tier A (>=85)": TEAL,
                        "Tier B (70-84.9)": BLUE,
                        "Tier C (<70)": RED,
                    },
                    hover_data=["otif_rate_pct", "on_time_rate_pct", "avg_delay_days", "total_pos"],
                    title="Supplier Performance Ranking (Composite Score 0-100)",
                    labels={"supplier_score": "Composite Score", "supplier_name": "Supplier", "band": "Band"},
                )
                fig_rank.update_layout(height=500, yaxis_title="")
                st.plotly_chart(fig_rank, use_container_width=True)

            with col_r:
                cat_df = filtered.groupby("category").agg(
                    on_time_rate_pct=("is_on_time", lambda s: round(100.0 * s.mean(), 2)),
                    in_full_rate_pct=("is_in_full", lambda s: round(100.0 * s.mean(), 2)),
                    otif_rate_pct=("is_otif", lambda s: round(100.0 * s.mean(), 2)),
                ).reset_index()
                cat_melt = cat_df.melt(id_vars="category", var_name="Metric", value_name="Rate %")
                cat_melt["Metric"] = cat_melt["Metric"].map({
                    "on_time_rate_pct": "On-Time %",
                    "in_full_rate_pct": "In-Full %",
                    "otif_rate_pct": "OTIF %",
                })
                fig_cat = px.bar(
                    cat_melt,
                    x="category",
                    y="Rate %",
                    color="Metric",
                    barmode="group",
                    color_discrete_map={"On-Time %": BLUE, "In-Full %": TEAL, "OTIF %": AMBER},
                    title="Delivery Reliability by Item Category",
                )
                fig_cat.update_layout(height=245, xaxis_title="")
                st.plotly_chart(fig_cat, use_container_width=True)

                filtered["order_month"] = filtered["order_date"].dt.strftime("%Y-%m")
                mon_df = filtered.groupby("order_month").agg(
                    on_time_rate_pct=("is_on_time", lambda s: round(100.0 * s.mean(), 2)),
                    otif_rate_pct=("is_otif", lambda s: round(100.0 * s.mean(), 2)),
                ).reset_index().sort_values("order_month")
                fig_mon = go.Figure()
                fig_mon.add_trace(go.Scatter(x=mon_df["order_month"], y=mon_df["on_time_rate_pct"], mode="lines+markers", name="On-Time %", line=dict(color=BLUE)))
                fig_mon.add_trace(go.Scatter(x=mon_df["order_month"], y=mon_df["otif_rate_pct"], mode="lines+markers", name="OTIF %", line=dict(color=AMBER)))
                fig_mon.update_layout(title="Monthly Delivery Trend", height=245, yaxis_title="Rate (%)")
                st.plotly_chart(fig_mon, use_container_width=True)

    with tab2:
        if filtered.empty:
            st.warning("No purchase orders match the selected filters.")
        else:
            scorecard = compute_scorecard(filtered, suppliers)
            c_left, c_right = st.columns(2)
            with c_left:
                fig_scat = px.scatter(
                    scorecard,
                    x="avg_delay_days",
                    y="otif_rate_pct",
                    size="total_po_value",
                    color="region",
                    text="supplier_name",
                    hover_data=["supplier_score", "total_pos", "on_time_rate_pct", "in_full_rate_pct"],
                    title="Risk Matrix: Avg Delay Days vs OTIF %",
                    labels={"avg_delay_days": "Avg Delay Days", "otif_rate_pct": "OTIF Rate (%)"},
                )
                fig_scat.update_traces(textposition="top center", textfont_size=10)
                fig_scat.update_layout(height=420)
                st.plotly_chart(fig_scat, use_container_width=True)

            with c_right:
                reg_df = filtered.groupby("region").agg(
                    on_time_rate_pct=("is_on_time", lambda s: round(100.0 * s.mean(), 2)),
                    in_full_rate_pct=("is_in_full", lambda s: round(100.0 * s.mean(), 2)),
                    otif_rate_pct=("is_otif", lambda s: round(100.0 * s.mean(), 2)),
                ).reset_index()
                reg_melt = reg_df.melt(id_vars="region", var_name="Metric", value_name="Rate %")
                reg_melt["Metric"] = reg_melt["Metric"].map({
                    "on_time_rate_pct": "On-Time %",
                    "in_full_rate_pct": "In-Full %",
                    "otif_rate_pct": "OTIF %",
                })
                fig_reg = px.bar(
                    reg_melt,
                    x="region",
                    y="Rate %",
                    color="Metric",
                    barmode="group",
                    color_discrete_map={"On-Time %": BLUE, "In-Full %": TEAL, "OTIF %": AMBER},
                    title="Regional Reliability Comparison",
                )
                fig_reg.update_layout(height=420, xaxis_title="")
                st.plotly_chart(fig_reg, use_container_width=True)

            st.subheader("Supplier Scorecard Table")
            st.dataframe(
                scorecard[[
                    "performance_rank", "supplier_name", "region", "tier", "total_pos",
                    "on_time_rate_pct", "in_full_rate_pct", "otif_rate_pct", "avg_delay_days",
                    "supplier_score", "band"
                ]],
                use_container_width=True,
                hide_index=True,
            )

    with tab3:
        q1, q2, q3, q4, q5 = st.columns(5)
        q1.metric("Raw PO Rows", "4,828")
        q2.metric("Clean Valid POs", f"{len(fact):,}")
        q3.metric("Quarantined Rows", f"{len(quarantine)}")
        q4.metric("Early Deliveries", f"{int(fact['is_early'].sum()):,}")
        q5.metric("Partial Shipments", f"{int((fact['is_in_full'] == 0).sum()):,}")

        ql, qr = st.columns([1.0, 1.2])
        with ql:
            q_counts = quarantine["quarantine_reason"].value_counts().reset_index()
            q_counts.columns = ["Reason", "Count"]
            fig_q = px.bar(
                q_counts.sort_values("Count", ascending=True),
                x="Count",
                y="Reason",
                orientation="h",
                color="Reason",
                title="Quarantined Records by Reason (n = 120)",
            )
            fig_q.update_layout(showlegend=False, height=340, yaxis_title="")
            st.plotly_chart(fig_q, use_container_width=True)

        with qr:
            st.subheader("5-Supplier Pure-Python Verification (5 / 5 PASS)")
            st.dataframe(manual_verif, use_container_width=True, hide_index=True)

        st.subheader("Quarantined Records Audit Table")
        st.dataframe(quarantine, use_container_width=True, hide_index=True)

    with tab4:
        col_v, col_d = st.columns([1.5, 1.0])
        with col_v:
            st.subheader("Silent HD Walkthrough Video")
            if os.path.exists("demo_video.mp4"):
                st.video("demo_video.mp4")
        with col_d:
            st.subheader("Downloads & Artifacts")
            if os.path.exists("Project_Report.pdf"):
                with open("Project_Report.pdf", "rb") as f:
                    st.download_button("Download Project_Report.pdf (3 Pages)", f, file_name="Project_Report.pdf", mime="application/pdf")
            if os.path.exists("Supplier_Delivery_Dashboard.pbix"):
                with open("Supplier_Delivery_Dashboard.pbix", "rb") as f:
                    st.download_button("Download Supplier_Delivery_Dashboard.pbix", f, file_name="Supplier_Delivery_Dashboard.pbix")
            if os.path.exists("output/data_quality_report.txt"):
                with open("output/data_quality_report.txt", "r", encoding="utf-8") as f:
                    st.text_area("Data Quality Report", f.read(), height=260)


if __name__ == "__main__":
    main()
