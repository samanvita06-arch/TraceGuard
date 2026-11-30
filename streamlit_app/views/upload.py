"""
Dataset Ingestion & Pipeline Runner for TraceGuard.
Features:
- Upload custom procurement CSV or Excel datasets
- One-click synthetic benchmark generator (500 transactions across 50 vendors with 7 injected fraud families)
- Real-time pipeline execution progress
- Download fully enriched audit dataset (with risk scores, 3-way match, SHAP, and fraud flags)
"""
from __future__ import annotations

import io
import time
from datetime import datetime
import pandas as pd
import streamlit as st

try:
    import data_service
except ImportError:
    from streamlit_app import data_service

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def show():
    st.markdown("""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:16px;">
        <div>
            <h1 style="font-size:24px; font-weight:700; margin:0 0 4px 0; color:#F9FAFB;">Dataset Ingestion & Pipeline Runner</h1>
            <p style="font-size:13px; color:#6B7280; margin:0;">Upload enterprise procurement data or synthesize calibrated test cases for end-to-end evaluation</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    pm = data_service.get_pipeline()

    col_up, col_synth = st.columns([1.2, 1.0])

    # ── Option 1: File Upload ─────────────────────────────────────────────────
    with col_up:
        st.markdown("<div class='section-header'>Option A: Upload Custom Procurement Records</div>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Upload Transaction File (CSV or Excel)",
            type=["csv", "xlsx", "xls"],
            help="Upload transactional procurement data containing PO, Invoice, and Goods Receipt fields."
        )

        if uploaded_file is not None:
            try:
                if uploaded_file.name.endswith(".csv"):
                    raw_df = pd.read_csv(uploaded_file)
                else:
                    raw_df = pd.read_excel(uploaded_file)

                st.success(f"File loaded successfully: {len(raw_df)} rows, {len(raw_df.columns)} columns.")

                if st.button("🚀 Process Uploaded Dataset through AI Pipeline", type="primary", use_container_width=True):
                    with st.status("Executing TraceGuard Pipeline...", expanded=True) as status:
                        st.write("1️⃣ Ingesting records & validating schema...")
                        time.sleep(0.4)
                        st.write("2️⃣ Performing Three-Way Match (PO ↔ GR ↔ Invoice)...")
                        time.sleep(0.4)
                        st.write("3️⃣ Computing Benford's Law Chi-Square & MAD Z-scores...")
                        time.sleep(0.4)
                        st.write("4️⃣ Constructing Vendor Entity Graph & finding clusters...")
                        time.sleep(0.4)
                        st.write("5️⃣ Scoring via Supervised Machine Learning Classifier...")
                        time.sleep(0.4)
                        st.write("6️⃣ Fusing Unified Risk Scores (0–100) & generating SHAP explanations...")

                        # Run pipeline
                        res = pm.run_pipeline(raw_df, pm.vendors_df)
                        status.update(label=f"Pipeline Completed in {res.get('execution_time_seconds', 0.8)}s!", state="complete", expanded=False)

                    st.balloons()
                    st.success(f"Processing complete! {res['flagged_transactions']} suspicious transactions flagged out of {res['total_transactions']}.")
            except Exception as e:
                st.error(f"Error parsing file: {e}")

    # ── Option 2: Synthetic Benchmark Generator ───────────────────────────────
    with col_synth:
        st.markdown("<div class='section-header'>Option B: Generate College Benchmark Data</div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background:#0B181D; border:1px solid #16363E; padding:16px; border-radius:6px; font-size:12px; color:#7AA2AC; margin-bottom:16px;">
            Synthesizes a realistic procurement environment:
            <ul style="margin:8px 0 0 16px; padding:0;">
                <li><b>500 Transactions</b> across <b>50 Vendors</b> and 7 Departments</li>
                <li><b>7 Fraud Families Injected</b>: Duplicate invoices, price inflation, ghost vendors, split POs, quantity shortfalls, fake shipments, and collusive rings</li>
                <li>Calibrated to real procurement benchmark distributions</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        n_txns = st.slider("Number of Transactions to Synthesize", min_value=200, max_value=1000, value=500, step=50)

        if st.button("⚡ Regenerate Benchmark Dataset & Run Pipeline", use_container_width=True):
            with st.status("Synthesizing data & executing pipeline...", expanded=True) as status:
                st.write("⚙️ Generating realistic procurement transactions...")
                time.sleep(0.3)
                st.write("💉 Injecting the 7 fraud family scenarios...")
                time.sleep(0.3)
                st.write("🔍 Running 3-Way Match, Anomaly Detectors & Graph Analytics...")
                time.sleep(0.3)
                st.write("🤖 Training ML Model & Computing SHAP attributions...")

                from app.core.data_generator import DataGenerator
                gen = DataGenerator(seed=int(time.time()) % 1000)
                new_txns, new_vends = gen.generate(n_transactions=n_txns)
                res = pm.run_pipeline(new_txns, new_vends, train_model=True)
                status.update(label=f"Dataset Ready! Processed {res['total_transactions']} records in {res['execution_time_seconds']}s", state="complete", expanded=False)

            st.toast("Benchmark data successfully generated and processed!")
            st.rerun()

    # ── Current Processed Dataset Summary & Download ──────────────────────────
    st.markdown("<div class='section-header'>Current Ingested Dataset Summary</div>", unsafe_allow_html=True)
    df_curr = pm.transactions_df

    if not df_curr.empty:
        c_tot, c_fl, c_exp, c_dl = st.columns([1, 1, 1, 1.2])
        with c_tot:
            st.metric("Total Records", f"{len(df_curr):,}")
        with c_fl:
            st.metric("Suspicious Flagged", f"{int((df_curr['risk_score'] >= 60).sum()):,}")
        with c_exp:
            st.metric("Risk Capital", f"${float(df_curr[df_curr['risk_score'] >= 60]['amount'].sum()):,.2f}")
        with c_dl:
            csv_bytes = df_curr.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Full Enriched Audit Dataset (CSV)",
                data=csv_bytes,
                file_name=f"traceguard_full_enriched_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )

        # Preview table
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        preview_cols = [
            "transaction_id", "vendor_name", "department", "category",
            "amount", "match_status", "discrepancy_amount", "risk_score", "risk_level"
        ]
        available_cols = [c for c in preview_cols if c in df_curr.columns]
        st.dataframe(df_curr[available_cols].head(15), use_container_width=True, hide_index=True)
    else:
        st.info("No active dataset loaded. Use one of the options above to ingest data.")
