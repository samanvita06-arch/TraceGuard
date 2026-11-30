"""
Fraud Detection & Statistical Anomaly Engine for TraceGuard.
Features:
- Technical deep-dives into the 7 Fraud Families:
  1. Duplicate Invoices
  2. Price Inflation
  3. Ghost Vendors
  4. Split Purchase Orders
  5. Quantity Shortfalls
  6. Fake Shipments
  7. Collusive Rings
- Statistical Anomaly Detection:
  - Benford's Law Chi-Square Test (Observed vs Expected Digit Frequencies)
  - Robust Z-Scores (Median Absolute Deviation)
  - Interquartile Range (IQR) Outlier Boundaries
- Filterable case dossier of flagged records per fraud family
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    import data_service
except ImportError:
    from streamlit_app import data_service
from app.config import BENFORD_EXPECTED, CATEGORY_PRICE_BENCHMARKS

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="IBM Plex Sans, sans-serif", color="#8FA8B0", size=12),
    margin=dict(l=10, r=10, t=30, b=10),
)

FRAUD_TYPES = [
    {
        "key": "duplicate_invoice",
        "label": "Duplicate Invoice",
        "icon": "📄",
        "engine": "Deterministic Hash Matching + Near-Duplicate Name Matching",
        "description": "Detection of re-submitted invoices with matching dollar amounts and POs, or slightly altered vendor names / invoice strings submitted within 30 days."
    },
    {
        "key": "price_inflation",
        "label": "Price Inflation",
        "icon": "📈",
        "engine": "Category Benchmark Variance + Robust Z-Score",
        "description": "Detection of unit prices exceeding market baseline ranges by >150%, indicating unauthorized markups, kickbacks, or inflated pricing."
    },
    {
        "key": "ghost_vendor",
        "label": "Ghost Vendor",
        "icon": "👻",
        "engine": "Entity Validation + Rapid Creation-to-Payment Lifecycle",
        "description": "Shell vendors registered recently (<30 days), lacking verified commercial addresses, sharing corporate email domains, or routing payments to unverified accounts."
    },
    {
        "key": "split_po",
        "label": "Split PO",
        "icon": "✂️",
        "engine": "Window Clustering Below Financial Delegation Limits",
        "description": "Series of consecutive purchase orders placed just under the $10,000 managerial approval threshold to bypass competitive bidding controls."
    },
    {
        "key": "quantity_shortfall",
        "label": "Quantity Shortfall",
        "icon": "📦",
        "engine": "Three-Way Match (Invoice Qty vs Warehouse GR Qty)",
        "description": "Billing for quantities exceeding physical warehouse receipts (GR), where the company pays for 100% of goods but receives only 60–80%."
    },
    {
        "key": "fake_shipment",
        "label": "Fake Shipment",
        "icon": "🚢",
        "engine": "Missing Goods Receipt + Phantom Delivery Timestamps",
        "description": "Invoices processed with zero receiving records (GR missing) or delivery dates registered anomalously far into the future."
    },
    {
        "key": "collusive_ring",
        "label": "Collusive Ring",
        "icon": "🕸️",
        "engine": "Graph Analytics (Betweenness Centrality & Shared Attributes)",
        "description": "Coordinated groups of seemingly independent vendors sharing bank accounts, physical addresses, or contact points to monopolize procurement tenders."
    },
]


def show():
    st.markdown("""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:16px;">
        <div>
            <h1 style="font-size:24px; font-weight:700; margin:0 0 4px 0; color:#F9FAFB;">Fraud Detection & Statistical Analytics</h1>
            <p style="font-size:13px; color:#6B7280; margin:0;">In-depth algorithmic analysis across the 7 procurement fraud families and statistical distributions</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    pm = data_service.get_pipeline()
    df = pm.transactions_df

    tab_families, tab_stats = st.tabs([
        "🛡️  The 7 Fraud Families",
        "📊  Statistical Anomaly Engine (Benford, Z-Score, IQR)"
    ])

    # ══════════════════════════════════════════════════════════════════════════
    # TAB 1: The 7 Fraud Families
    # ══════════════════════════════════════════════════════════════════════════
    with tab_families:
        # Fraud Family Selection Ribbon
        family_labels = [f"{f['icon']} {f['label']}" for f in FRAUD_TYPES]
        selected_tab_idx = st.radio(
            "Select Fraud Family",
            options=range(len(FRAUD_TYPES)),
            format_func=lambda i: family_labels[i],
            horizontal=True,
            label_visibility="collapsed"
        )
        selected_fraud = FRAUD_TYPES[selected_tab_idx]

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        # Overview Header Card for Selected Fraud Family
        matching_txns = df[df["fraud_flags"].apply(lambda flags: selected_fraud["key"] in flags)] if not df.empty else pd.DataFrame()
        count = len(matching_txns)
        exposure = float(matching_txns["amount"].sum()) if count > 0 else 0.0
        avg_score = float(matching_txns["risk_score"].mean()) if count > 0 else 0.0

        st.markdown(f"""
        <div style="background:#0B181D; border:1px solid #16363E; border-left:4px solid #00D4C4; padding:18px 20px; border-radius:6px; margin-bottom:16px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                <div>
                    <h3 style="margin:0 0 4px 0; font-size:18px; color:#FFFFFF; font-weight:700;">
                        {selected_fraud['icon']} {selected_fraud['label']}
                    </h3>
                    <p style="margin:0 0 10px 0; font-size:13px; color:#7AA2AC;">{selected_fraud['description']}</p>
                    <span style="font-size:11px; color:#00E5D4; background:rgba(0,122,122,0.18); border:1px solid rgba(0,212,196,0.35); padding:3px 8px; border-radius:4px; font-weight:600;">
                        Engine: {selected_fraud['engine']}
                    </span>
                </div>
                <div style="display:flex; gap:20px; text-align:right;">
                    <div>
                        <div style="font-size:11px; color:#7AA2AC; text-transform:uppercase; font-weight:600;">Flagged Incidents</div>
                        <div style="font-size:22px; font-weight:700; color:#FFFFFF;">{count:,}</div>
                    </div>
                    <div>
                        <div style="font-size:11px; color:#7AA2AC; text-transform:uppercase; font-weight:600;">Capital at Risk</div>
                        <div style="font-size:22px; font-weight:700; color:#FF4D4D;">${exposure:,.2f}</div>
                    </div>
                    <div>
                        <div style="font-size:11px; color:#7AA2AC; text-transform:uppercase; font-weight:600;">Avg Risk Score</div>
                        <div style="font-size:22px; font-weight:700; color:#FFB703;">{round(avg_score, 1)} / 100</div>
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Flagged Transactions in this category
        st.markdown(f"<div class='section-header'>Flagged Incidents: {selected_fraud['label']}</div>", unsafe_allow_html=True)

        if not matching_txns.empty:
            table_display = []
            for _, r in matching_txns.iterrows():
                table_display.append({
                    "TXN ID": r["transaction_id"],
                    "Invoice #": r.get("invoice_number", ""),
                    "PO #": r.get("po_number", ""),
                    "Vendor": r.get("vendor_name", ""),
                    "Category": r.get("category", ""),
                    "Amount": f"${r.get('amount', 0.0):,.2f}",
                    "3-Way Match": r.get("match_status", "MATCHED"),
                    "Risk Score": f"{round(r.get('risk_score', 0.0), 1)} / 100",
                    "Severity": r.get("risk_level", "HIGH"),
                })
            st.dataframe(pd.DataFrame(table_display), use_container_width=True, hide_index=True, height=260)
        else:
            st.info(f"No active incidents flagged under {selected_fraud['label']}.")

    # ══════════════════════════════════════════════════════════════════════════
    # TAB 2: Statistical Anomaly Engine (Benford, Z-Score, IQR)
    # ══════════════════════════════════════════════════════════════════════════
    with tab_stats:
        st.markdown("""
        <p style="font-size:13px; color:#9CA3AF; margin-bottom:16px;">
            Statistical fraud auditing analyzes continuous mathematical distributions to identify synthetic manipulation,
            threshold clustering, and anomalous financial deviations without requiring labeled historical records.
        </p>
        """, unsafe_allow_html=True)

        col_b, col_z = st.columns(2)

        # 1. Benford's Law Chi-Square Test
        with col_b:
            st.markdown("<div class='section-header'>Benford's Law: Leading Digit Distribution</div>", unsafe_allow_html=True)

            benford_res = pm.anomaly_detector.benford_analysis(df["amount"]) if not df.empty else {}
            obs_freq = benford_res.get("digit_frequencies", {})
            digits = list(range(1, 10))
            observed_pct = [obs_freq.get(d, 0.0) * 100 for d in digits]
            expected_pct = [BENFORD_EXPECTED[d] * 100 for d in digits]

            fig_benford = go.Figure()
            fig_benford.add_trace(go.Bar(
                x=[f"Digit {d}" for d in digits],
                y=observed_pct,
                name="Observed Invoices",
                marker_color="#00D4C4",
            ))
            fig_benford.add_trace(go.Scatter(
                x=[f"Digit {d}" for d in digits],
                y=expected_pct,
                name="Benford Expected",
                mode="lines+markers",
                line=dict(color="#FFB703", width=2.5, dash="dot"),
                marker=dict(size=7, color="#FFB703"),
            ))
            fig_benford.update_layout(
                **CHART_LAYOUT,
                height=280,
                xaxis=dict(showgrid=False, color="#7AA2AC"),
                yaxis=dict(title="Frequency (%)", showgrid=True, gridcolor="#16363E", color="#7AA2AC"),
            )
            st.plotly_chart(fig_benford, use_container_width=True, config=PLOTLY_CONFIG)

            chi2 = benford_res.get("chi2_stat", 0.0)
            pval = benford_res.get("p_value", 1.0)
            is_anom = benford_res.get("is_anomalous", False)
            st.markdown(f"""
            <div style="background:#0B181D; border:1px solid #16363E; padding:10px 14px; border-radius:6px; font-size:12px;">
                <b>Chi-Squared Stat:</b> <code>{chi2}</code> &nbsp;|&nbsp;
                <b>p-value:</b> <code>{pval:.6f}</code> &nbsp;|&nbsp;
                <b>Status:</b> <span style="color:{'#FF4D4D' if is_anom else '#00E5D4'}; font-weight:700;">
                    {'ANOMALOUS (p < 0.05)' if is_anom else 'NORMAL FIT'}
                </span>
            </div>
            """, unsafe_allow_html=True)

        # 2. Robust Z-Scores & Outliers (MAD)
        with col_z:
            st.markdown("<div class='section-header'>Robust Z-Scores & Outlier Boundaries (MAD)</div>", unsafe_allow_html=True)

            if not df.empty:
                amounts = df["amount"].values
                zscores = df["amount_zscore"].values
                flags = df["is_fraud"].values

                fig_z = go.Figure()
                fig_z.add_trace(go.Scatter(
                    x=amounts[~flags],
                    y=zscores[~flags],
                    mode="markers",
                    name="Normal (<3.0σ)",
                    marker=dict(size=5, color="rgba(0, 122, 122, 0.45)"),
                ))
                fig_z.add_trace(go.Scatter(
                    x=amounts[flags],
                    y=zscores[flags],
                    mode="markers",
                    name="Flagged (MAD Outlier)",
                    marker=dict(size=7, color="#FF3333"),
                ))
                # Add 3.0 sigma threshold lines
                fig_z.add_hline(y=3.0, line_dash="dash", line_color="#FF3333", annotation_text="+3.0σ Threshold")
                fig_z.add_hline(y=-3.0, line_dash="dash", line_color="#FF3333", annotation_text="-3.0σ Threshold")

                fig_z.update_layout(
                    **CHART_LAYOUT,
                    height=280,
                    xaxis=dict(title="Invoiced Amount ($)", showgrid=True, gridcolor="#16363E", color="#7AA2AC"),
                    yaxis=dict(title="Robust Z-Score", showgrid=True, gridcolor="#16363E", color="#7AA2AC"),
                )
                st.plotly_chart(fig_z, use_container_width=True, config=PLOTLY_CONFIG)

                z_anom_count = int(df["zscore_flag"].sum()) if "zscore_flag" in df.columns else 0
                iqr_anom_count = int(df["iqr_flag"].sum()) if "iqr_flag" in df.columns else 0
                st.markdown(f"""
                <div style="background:#0B181D; border:1px solid #16363E; padding:10px 14px; border-radius:6px; font-size:12px;">
                    <b>Z-Score Flags (|z| > 3.0):</b> <code>{z_anom_count}</code> &nbsp;|&nbsp;
                    <b>IQR Outlier Flags:</b> <code>{iqr_anom_count}</code> &nbsp;|&nbsp;
                    <b>Method:</b> Median Absolute Deviation (MAD)
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("No transaction data available for Z-score plot.")
