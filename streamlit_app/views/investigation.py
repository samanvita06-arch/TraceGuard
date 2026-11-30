"""
Investigation Workspace for TraceGuard.
Features:
- Forensic dossier for any flagged transaction or alert
- 3-Way Match Reconciliation cross-examination (PO vs GR vs Invoice)
- Full evidentiary docket (Rule breaches, statistical anomalies, entity graph cartels)
- SHAP Explainability waterfall attribution
- Auditor Case Determination workflow (Confirm Fraud, Clear False Positive, Escalate, Request Docs)
- Persistent Audit Decision Log with timestamps and notes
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
    margin=dict(l=10, r=10, t=20, b=10),
)


def show():
    st.markdown("""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:16px;">
        <div>
            <h1 style="font-size:24px; font-weight:700; margin:0 0 4px 0; color:#F9FAFB;">Auditor Investigation Workspace</h1>
            <p style="font-size:13px; color:#6B7280; margin:0;">Examine forensic evidentiary dossiers, review AI explainability, and render formal audit decisions</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    pm = data_service.get_pipeline()
    df = pm.transactions_df

    if df.empty:
        st.warning("No transactions available. Please generate or upload data.")
        return

    # Filter to transactions with elevated risk for the selector, or allow all
    flagged_txns = df[df["risk_score"] >= 40.0].sort_values("risk_score", ascending=False)
    if flagged_txns.empty:
        flagged_txns = df.sort_values("risk_score", ascending=False)

    options_list = flagged_txns["transaction_id"].tolist()

    # Pre-select if redirected from Transaction Monitor
    preselect_id = st.session_state.get("investigate_txn_id")
    default_idx = 0
    if preselect_id and preselect_id in options_list:
        default_idx = options_list.index(preselect_id)

    c_sel, _ = st.columns([2, 1])
    with c_sel:
        selected_id = st.selectbox(
            "Select Flagged Case Dossier to Investigate",
            options=options_list,
            index=default_idx,
            format_func=lambda tid: f"{tid} — {flagged_txns[flagged_txns['transaction_id'] == tid]['vendor_name'].iloc[0]} (Risk: {flagged_txns[flagged_txns['transaction_id'] == tid]['risk_score'].iloc[0]}/100)"
        )

    tx = flagged_txns[flagged_txns["transaction_id"] == selected_id].iloc[0]

    # ── Case Header Banner ────────────────────────────────────────────────────
    risk_col = "#FF3333" if tx["risk_level"] == "CRITICAL" else "#FFB703" if tx["risk_level"] == "HIGH" else "#00D4C4"
    flags = tx.get("fraud_flags", [])
    flags_html = " ".join([f"<span class='badge-critical'>{f.replace('_', ' ').upper()}</span>" for f in flags])

    st.markdown(f"""
    <div style="background:#0B181D; border:1px solid #16363E; border-left:4px solid {risk_col}; padding:18px 22px; border-radius:6px; margin: 16px 0;">
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
                <div style="display:flex; align-items:center; gap:12px; margin-bottom:6px;">
                    <span style="font-size:20px; font-weight:700; color:#FFFFFF; font-family:'Fira Code',monospace;">{tx['transaction_id']}</span>
                    <span style="background:{risk_col}22; color:{risk_col}; border:1px solid {risk_col}55; padding:3px 10px; border-radius:4px; font-size:12px; font-weight:700;">
                        {tx['risk_level']} RISK
                    </span>
                    {flags_html}
                </div>
                <div style="font-size:13px; color:#7AA2AC;">
                    Vendor: <b style="color:#FFFFFF;">{tx.get('vendor_name', 'Unknown')}</b> ({tx.get('vendor_id', '')}) &nbsp;|&nbsp;
                    Department: <b style="color:#FFFFFF;">{tx.get('department', 'Operations')}</b> &nbsp;|&nbsp;
                    Invoiced Amount: <b style="color:#FFFFFF;">${tx.get('amount', 0.0):,.2f}</b>
                </div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:11px; color:#7AA2AC; text-transform:uppercase; font-weight:600;">Calibrated Risk Score</div>
                <div style="font-size:32px; font-weight:800; color:{risk_col}; line-height:1;">
                    {round(tx['risk_score'], 1)}<span style="font-size:14px; color:#7AA2AC;"> / 100</span>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── 3-Way Match Verification & Relational Evidence ────────────────────────
    col_3way, col_evidence = st.columns([1.2, 1.0])

    with col_3way:
        st.markdown("<div class='section-header'>Three-Way Match Verification Table</div>", unsafe_allow_html=True)
        po_amt = tx.get("po_amount", 0.0)
        gr_amt = tx.get("gr_amount")
        inv_amt = tx.get("invoice_amount", 0.0)
        po_num = tx.get("po_number", "—")
        gr_num = tx.get("gr_number", "—")
        inv_num = tx.get("invoice_number", "—")
        inv_qty = tx.get("invoice_quantity", 1.0)
        gr_qty = tx.get("gr_quantity", "—")
        m_status = tx.get("match_status", "MATCHED")

        table_html = f"""
        <table style="width:100%; border-collapse:collapse; background:#0B181D; border:1px solid #16363E; border-radius:6px; font-size:12px;">
            <thead>
                <tr style="background:#071317; border-bottom:1px solid #16363E; text-align:left; color:#7AA2AC;">
                    <th style="padding:10px;">Document</th>
                    <th style="padding:10px;">Reference #</th>
                    <th style="padding:10px;">Quantity</th>
                    <th style="padding:10px;">Total Amount</th>
                    <th style="padding:10px;">Status</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom:1px solid #142C33;">
                    <td style="padding:10px; color:#7AA2AC;">Purchase Order (PO)</td>
                    <td style="padding:10px; font-family:'Fira Code',monospace; color:#00D4C4;">{po_num}</td>
                    <td style="padding:10px;">{tx.get('quantity', 1.0):.0f} units</td>
                    <td style="padding:10px; font-weight:600; color:#FFFFFF;">${po_amt:,.2f}</td>
                    <td style="padding:10px; color:#00E5D4;">Authorized</td>
                </tr>
                <tr style="border-bottom:1px solid #142C33;">
                    <td style="padding:10px; color:#7AA2AC;">Goods Receipt (GR)</td>
                    <td style="padding:10px; font-family:'Fira Code',monospace; color:#00D4C4;">{gr_num if gr_num else '<span style=\"color:#FF4D4D;\">NONE</span>'}</td>
                    <td style="padding:10px;">{f"{gr_qty:.0f} units" if gr_qty != '—' and pd.notna(gr_qty) else '<span style=\"color:#FF4D4D;\">0 units</span>'}</td>
                    <td style="padding:10px; font-weight:600; color:#FFFFFF;">{"$" + f"{gr_amt:,.2f}" if gr_amt is not None and pd.notna(gr_amt) else '<span style=\"color:#FF4D4D;\">MISSING GR</span>'}</td>
                    <td style="padding:10px; color:{'#00E5D4' if gr_amt is not None and pd.notna(gr_amt) else '#FF4D4D'};">
                        {'Received' if gr_amt is not None and pd.notna(gr_amt) else 'Unreceived'}
                    </td>
                </tr>
                <tr style="border-bottom:1px solid #142C33;">
                    <td style="padding:10px; color:#7AA2AC;">Vendor Invoice</td>
                    <td style="padding:10px; font-family:'Fira Code',monospace; color:#00D4C4;">{inv_num}</td>
                    <td style="padding:10px;">{inv_qty:.0f} units</td>
                    <td style="padding:10px; font-weight:600; color:#FFFFFF;">${inv_amt:,.2f}</td>
                    <td style="padding:10px; color:#FFB703;">Payment Claimed</td>
                </tr>
                <tr style="background:#071317; font-weight:700;">
                    <td style="padding:10px; color:#FFFFFF;" colspan="3">Discrepancy Variance:</td>
                    <td style="padding:10px; color:{'#00E5D4' if tx.get('discrepancy_amount', 0) == 0 else '#FF4D4D'};">
                        ${tx.get('discrepancy_amount', 0.0):,.2f} ({tx.get('discrepancy_pct', 0.0):.1f}%)
                    </td>
                    <td style="padding:10px; color:{'#00E5D4' if m_status == 'MATCHED' else '#FF4D4D'};">
                        {m_status}
                    </td>
                </tr>
            </tbody>
        </table>
        """
        st.markdown(table_html, unsafe_allow_html=True)

    with col_evidence:
        st.markdown("<div class='section-header'>Evidentiary Findings & Indicators</div>", unsafe_allow_html=True)
        findings = []

        if "duplicate_invoice" in flags:
            findings.append("⚠️ <b>Duplicate Invoice Pattern:</b> Hash match detected on invoice amount and PO number.")
        if "price_inflation" in flags:
            unit_p = tx.get("unit_price", 0.0)
            findings.append(f"⚠️ <b>Price Inflation:</b> Unit price (${unit_p:,.2f}) deviates significantly from category benchmark.")
        if "ghost_vendor" in flags:
            findings.append(f"⚠️ <b>Ghost / Shell Vendor:</b> Vendor registered recently ({tx.get('vendor_age_days')} days ago) with immediate high-value invoice.")
        if "split_po" in flags:
            findings.append("⚠️ <b>Split PO Evasion:</b> Transaction amount is immediately below the $10,000 threshold with repeated orders.")
        if "quantity_shortfall" in flags:
            findings.append(f"⚠️ <b>Quantity Shortfall:</b> Billed for {inv_qty:.0f} units but goods receipt records only {gr_qty} units.")
        if "fake_shipment" in flags:
            findings.append("⚠️ <b>Fake Shipment:</b> Payment demanded without any Goods Receipt (GR) confirmation.")
        if "collusive_ring" in flags:
            findings.append(f"⚠️ <b>Collusive Cartel Member:</b> Vendor links to Cluster #{tx.get('cluster_id')} sharing bank or address.")

        if not findings:
            findings.append("ℹ️ Standard transaction within normal operational parameters.")

        for f in findings:
            st.markdown(f"""
            <div style="background:#0B181D; border:1px solid #16363E; padding:10px 14px; border-radius:6px; font-size:12px; margin-bottom:8px; color:#FFFFFF;">
                {f}
            </div>
            """, unsafe_allow_html=True)

    # ── SHAP Feature Attribution ──────────────────────────────────────────────
    st.markdown("<div class='section-header'>AI Model Explainability (SHAP Value Breakdown)</div>", unsafe_allow_html=True)
    shap_data = data_service.get_transaction_shap(selected_id)
    if shap_data and "top_factors" in shap_data and shap_data["top_factors"]:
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
        ))
        fig_shap.update_layout(
            **CHART_LAYOUT,
            height=200,
            xaxis=dict(title="Contribution to Fraud Probability (Points)", showgrid=True, gridcolor="#16363E"),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_shap, use_container_width=True, config=PLOTLY_CONFIG)
        st.plotly_chart(fig_shap, use_container_width=True, config=PLOTLY_CONFIG)

    # ── Auditor Decision Workflow ─────────────────────────────────────────────
    st.markdown("<div class='section-header'>Formal Case Determination & Auditor Action</div>", unsafe_allow_html=True)

    with st.form(key=f"decision_form_{selected_id}"):
        col_act, col_auditor = st.columns([1.5, 1.0])

        with col_act:
            decision = st.selectbox(
                "Select Determination Action",
                options=[
                    "CONFIRM_FRAUD",
                    "CLEAR_FALSE_POSITIVE",
                    "ESCALATE_LEGAL",
                    "REQUEST_VENDOR_DOCS"
                ],
                format_func=lambda d: {
                    "CONFIRM_FRAUD": "🚨 Confirm Fraud — Freeze Payment & Initiate Recovery",
                    "CLEAR_FALSE_POSITIVE": "✅ Clear Case — Validated Operational Variance (False Positive)",
                    "ESCALATE_LEGAL": "⚖️ Escalate — Transfer Case to Legal & Corporate Audit",
                    "REQUEST_VENDOR_DOCS": "📄 Request Documentation — Place Temporary Hold on Invoice",
                }.get(d, d)
            )

        with col_auditor:
            auditor_name = st.text_input("Auditor Name / Badge ID", value="Senior Auditor A. Rao")

        notes = st.text_area(
            "Auditor Justification & Investigation Notes",
            placeholder="Document rationale, evidence reviewed, cross-checks performed...",
            height=80
        )

        submitted = st.form_submit_button("💾 Commit Formal Audit Decision", use_container_width=True)
        if submitted:
            rec = data_service.record_investigation_decision(
                transaction_id=selected_id,
                decision=decision,
                auditor=auditor_name,
                notes=notes
            )
            st.success(f"Audit decision committed successfully for transaction {selected_id} at {rec.get('timestamp', '')}!")

    # ── Persistent Audit Decision History Log ─────────────────────────────────
    st.markdown("<div class='section-header'>Case Decision Audit Trail</div>", unsafe_allow_html=True)
    all_decisions = data_service.get_investigations()

    if all_decisions:
        log_rows = []
        for d in reversed(all_decisions):
            log_rows.append({
                "Timestamp": d.get("timestamp", "")[:19].replace("T", " "),
                "Transaction ID": d.get("transaction_id", ""),
                "Auditor": d.get("auditor", ""),
                "Action Taken": d.get("decision", ""),
                "Investigation Notes": d.get("notes", ""),
            })
        st.dataframe(pd.DataFrame(log_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No prior decisions recorded. Submit a decision above to log to the audit trail.")
