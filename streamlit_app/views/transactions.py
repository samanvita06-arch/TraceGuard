"""
Transaction Monitor for TraceGuard.
Features:
- Multi-dimensional search (TXN ID, Vendor Name, Invoice #, PO #)
- Multi-filter controls (Risk Level, Fraud Category, Department, Date Range)
- Interactive tabular grid with custom badges (Risk score, 3-Way Match status)
- Transaction Deep-Dive Inspector:
  - 3-Way Match Reconciliation Audit (PO vs GR vs Invoice)
  - Statistical deviations (Robust Z-Score, IQR, Benford Digit)
  - Interactive SHAP Feature Attribution Waterfall Chart
- CSV Export of filtered transactions
"""
from __future__ import annotations

from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    import data_service
except ImportError:
    from streamlit_app import data_service

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="IBM Plex Sans, sans-serif", color="#8FA8B0", size=11),
    margin=dict(l=10, r=10, t=30, b=10),
)

RISK_COLORS = {
    "LOW": "#007A7A",
    "MEDIUM": "#00D4C4",
    "HIGH": "#FFB703",
    "CRITICAL": "#FF3333",
}


def show():
    st.markdown("""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:16px;">
        <div>
            <h1 style="font-size:24px; font-weight:700; margin:0 0 4px 0; color:#F9FAFB;">Transaction Monitor & Audit</h1>
            <p style="font-size:13px; color:#6B7280; margin:0;">Search, filter, inspect and cross-examine procurement transactions and reconciliations</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Search & Filter Controls Bar ──────────────────────────────────────────
    with st.container():
        c_search, c_risk, c_type, c_dept = st.columns([1.5, 0.9, 1.1, 0.9])

        with c_search:
            search_query = st.text_input(
                "Search",
                placeholder="Search TXN ID, Vendor, Invoice # or PO #...",
                label_visibility="collapsed"
            )

        with c_risk:
            risk_filter = st.selectbox(
                "Risk Level",
                ["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"],
                index=0,
                label_visibility="collapsed"
            )

        with c_type:
            fraud_type_filter = st.selectbox(
                "Fraud Type",
                [
                    "ALL",
                    "duplicate_invoice",
                    "price_inflation",
                    "ghost_vendor",
                    "split_po",
                    "quantity_shortfall",
                    "fake_shipment",
                    "collusive_ring"
                ],
                format_func=lambda x: "All Fraud Types" if x == "ALL" else x.replace("_", " ").title(),
                index=0,
                label_visibility="collapsed"
            )

        with c_dept:
            dept_filter = st.selectbox(
                "Department",
                ["ALL", "Procurement", "Operations", "IT", "Finance", "Logistics", "HR", "R&D"],
                index=0,
                label_visibility="collapsed"
            )

    # Query filtered transactions
    result = data_service.get_transactions(
        search=search_query if search_query else None,
        risk_level=risk_filter,
        fraud_type=fraud_type_filter,
        department=dept_filter,
        limit=500
    )
    items = result.get("items", [])
    total_found = result.get("total", 0)

    # Status ribbon & CSV download button
    col_stat, col_dl = st.columns([2, 1])
    with col_stat:
        st.markdown(f"<div style='font-size:12px; color:#6B7280; padding:6px 0;'>Showing <b>{len(items)}</b> of <b>{total_found}</b> matching transactions</div>", unsafe_allow_html=True)
    with col_dl:
        if items:
            df_export = pd.DataFrame(items)
            csv_data = df_export.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Export Filtered CSV",
                data=csv_data,
                file_name=f"traceguard_transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )

    if not items:
        st.warning("No transactions matched your current search and filter criteria.")
        return

    # ── Display Interactive Grid ──────────────────────────────────────────────
    display_rows = []
    for it in items:
        # Match badge
        m_status = it.get("match_status", "MATCHED")
        if m_status == "MATCHED":
            m_icon = "🟢 MATCHED"
        elif m_status == "PARTIAL":
            m_icon = "🟡 PARTIAL"
        else:
            m_icon = "🔴 UNMATCHED"

        # Flags summary
        flags = it.get("fraud_flags", [])
        flags_str = ", ".join([f.replace("_", " ") for f in flags[:2]]) if flags else "—"

        display_rows.append({
            "Transaction ID": it["transaction_id"],
            "Vendor": it.get("vendor_name", ""),
            "Department": it.get("department", ""),
            "Category": it.get("category", ""),
            "Invoiced Amount": f"${it.get('amount', 0.0):,.2f}",
            "3-Way Match": m_icon,
            "Discrepancy": f"${it.get('discrepancy_amount', 0.0):,.2f}" if it.get("discrepancy_amount", 0) != 0 else "$0.00",
            "Risk Score": f"{round(it.get('risk_score', 0.0), 1)} / 100",
            "Risk Level": it.get("risk_level", "LOW"),
            "Detected Flags": flags_str,
        })

    grid_df = pd.DataFrame(display_rows)
    st.dataframe(
        grid_df,
        use_container_width=True,
        hide_index=True,
        height=320,
    )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # ── Transaction Deep-Dive Inspector ───────────────────────────────────────
    st.markdown("<div class='section-header'>Transaction Forensic Inspector & SHAP Explainability</div>", unsafe_allow_html=True)

    selected_id = st.selectbox(
        "Select Transaction to Inspect",
        options=[it["transaction_id"] for it in items],
        format_func=lambda tid: f"{tid} — {next((it.get('vendor_name') for it in items if it['transaction_id'] == tid), '')} (${next((it.get('amount', 0) for it in items if it['transaction_id'] == tid), 0):,.2f})",
        index=0
    )

    if selected_id:
        tx_detail = next((it for it in items if it["transaction_id"] == selected_id), None)
        if not tx_detail:
            tx_detail = data_service.get_transaction_detail(selected_id)

        if tx_detail:
            # 1. Forensic Summary Cards
            col_rec, col_stat, col_graph = st.columns(3)

            with col_rec:
                st.markdown(f"""
                <div class="info-card">
                    <div style="font-size:11px; font-weight:700; color:#00D4C4; text-transform:uppercase; margin-bottom:8px;">
                        Reconciliation (3-Way Match)
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px; font-size:12px;">
                        <span style="color:#7AA2AC;">Purchase Order (PO):</span>
                        <span style="color:#FFFFFF; font-weight:600;">${tx_detail.get('po_amount', 0.0):,.2f}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px; font-size:12px;">
                        <span style="color:#7AA2AC;">Goods Receipt (GR):</span>
                        <span style="color:#FFFFFF; font-weight:600;">{"$" + f"{tx_detail['gr_amount']:,.2f}" if tx_detail.get('gr_amount') is not None else '<span style=\"color:#FF4D4D;\">MISSING GR</span>'}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:12px;">
                        <span style="color:#7AA2AC;">Vendor Invoice:</span>
                        <span style="color:#FFFFFF; font-weight:600;">${tx_detail.get('invoice_amount', 0.0):,.2f}</span>
                    </div>
                    <div style="border-top:1px solid #16363E; padding-top:6px; display:flex; justify-content:space-between; font-size:12px;">
                        <span style="color:#7AA2AC;">Reconciliation Status:</span>
                        <span style="font-weight:700; color:{'#00E5D4' if tx_detail.get('match_status') == 'MATCHED' else '#FF4D4D'};">{tx_detail.get('match_status', 'MATCHED')}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with col_stat:
                st.markdown(f"""
                <div class="info-card">
                    <div style="font-size:11px; font-weight:700; color:#FFB703; text-transform:uppercase; margin-bottom:8px;">
                        Statistical Outlier Analysis
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px; font-size:12px;">
                        <span style="color:#7AA2AC;">Robust Z-Score (MAD):</span>
                        <span style="color:{'#FF4D4D' if abs(tx_detail.get('amount_zscore', 0)) > 3.0 else '#00E5D4'}; font-weight:600;">{round(tx_detail.get('amount_zscore', 0), 2)}σ</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px; font-size:12px;">
                        <span style="color:#7AA2AC;">IQR Bound Outlier:</span>
                        <span style="color:{'#FF4D4D' if tx_detail.get('iqr_flag') == 1 else '#00E5D4'}; font-weight:600;">{'YES (Outlier)' if tx_detail.get('iqr_flag') == 1 else 'NO'}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:12px;">
                        <span style="color:#7AA2AC;">Benford Leading Digit:</span>
                        <span style="color:#FFFFFF; font-weight:600;">Digit {tx_detail.get('benford_digit', '—')}</span>
                    </div>
                    <div style="border-top:1px solid #16363E; padding-top:6px; display:flex; justify-content:space-between; font-size:12px;">
                        <span style="color:#7AA2AC;">Anomaly Score:</span>
                        <span style="font-weight:700; color:#FFB703;">{round(tx_detail.get('anomaly_score', 0.0)*100, 1)} / 100</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with col_graph:
                st.markdown(f"""
                <div class="info-card">
                    <div style="font-size:11px; font-weight:700; color:#D946EF; text-transform:uppercase; margin-bottom:8px;">
                        Entity Network & Relational Risk
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px; font-size:12px;">
                        <span style="color:#7AA2AC;">Vendor ID:</span>
                        <span style="color:#FFFFFF; font-weight:600;">{tx_detail.get('vendor_id', '')}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:4px; font-size:12px;">
                        <span style="color:#7AA2AC;">Graph Risk Score:</span>
                        <span style="color:{'#FF4D4D' if tx_detail.get('graph_risk_score', 0) > 0.4 else '#00E5D4'}; font-weight:600;">{round(tx_detail.get('graph_risk_score', 0.0)*100, 1)} / 100</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:12px;">
                        <span style="color:#7AA2AC;">Collusive Ring ID:</span>
                        <span style="color:#D946EF; font-weight:600;">{f"Cluster #{tx_detail.get('cluster_id')}" if pd.notna(tx_detail.get('cluster_id')) else 'None (Isolated)'}</span>
                    </div>
                    <div style="border-top:1px solid #16363E; padding-top:6px; display:flex; justify-content:space-between; font-size:12px;">
                        <span style="color:#7AA2AC;">Vendor Tenure:</span>
                        <span style="font-weight:700; color:{'#FF4D4D' if tx_detail.get('is_new_vendor') else '#FFFFFF'};">
                            {tx_detail.get('vendor_age_days', 365)} days {'(NEW)' if tx_detail.get('is_new_vendor') else ''}
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            # 2. SHAP Explainability Waterfall Chart
            st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
            shap_data = data_service.get_transaction_shap(selected_id)
            if shap_data and "top_factors" in shap_data and shap_data["top_factors"]:
                st.markdown("""
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-size:12px; font-weight:600; color:#7AA2AC; text-transform:uppercase;">
                        SHAP Feature Attribution: Why did the AI flag this transaction?
                    </span>
                    <span style="font-size:11px; color:#00D4C4;">Baseline Risk: 15.0% → Model Output: """ + f"{shap_data.get('predicted_fraud_prob', 0)}%" + """</span>
                </div>
                """, unsafe_allow_html=True)

                factors = shap_data["top_factors"]
                labels = [f["label"] for f in factors]
                impacts = [f["impact"] for f in factors]
                bar_colors = ["#FF3333" if imp > 0 else "#00D4C4" for imp in impacts]

                fig_shap = go.Figure(go.Bar(
                    x=impacts,
                    y=labels,
                    orientation="h",
                    marker_color=bar_colors,
                    text=[f"{'+' if imp > 0 else ''}{imp:.1f} pts" for imp in impacts],
                    textposition="auto",
                    hoverinfo="y+x"
                ))
                fig_shap.update_layout(
                    **CHART_LAYOUT,
                    height=220,
                    xaxis=dict(
                        title="Risk Contribution (Points)",
                        zeroline=True,
                        zerolinecolor="#007A7A",
                        zerolinewidth=2,
                        showgrid=True,
                        gridcolor="#16363E"
                    ),
                    yaxis=dict(autorange="reversed"),
                )
                st.plotly_chart(fig_shap, use_container_width=True, config=PLOTLY_CONFIG)
                st.plotly_chart(fig_shap, use_container_width=True, config=PLOTLY_CONFIG)
            else:
                st.info("Transaction risk is within baseline parameters; no elevated SHAP risk drivers detected.")

            # 3. Action button: Redirect to Investigation
            c_action, _ = st.columns([1.5, 3])
            with c_action:
                if st.button("⚖️ Open in Investigation Workspace", key=f"inv_btn_{selected_id}", use_container_width=True):
                    st.session_state["investigate_txn_id"] = selected_id
                    st.toast(f"Transaction {selected_id} queued for investigation. Click 'Investigation' in sidebar to review.")
