"""
FastAPI Backend for TraceGuard Intelligence Platform.
Provides RESTful APIs for:
- Executive summaries and metrics
- Transaction monitoring with filtering and search
- Detailed 3-Way match and SHAP explainability
- Fraud category analytics and statistical anomalies
- Graph analytics for collusive rings
- Auditor investigation decisions
- Dataset upload and pipeline triggering
"""
from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import CATEGORY_PRICE_BENCHMARKS
from app.core.pipeline import PipelineManager

app = FastAPI(
    title="TraceGuard API",
    description="Explainable AI-Based Supply Chain Fraud Detection System",
    version="1.0.0",
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pm = PipelineManager.get_instance()


class InvestigationDecisionRequest(BaseModel):
    transaction_id: str
    decision: str
    auditor: str
    notes: str


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "TraceGuard Intelligence API", "version": "1.0.0"}


@app.get("/api/summary")
def get_summary():
    return pm.get_summary()


@app.get("/api/transactions")
def get_transactions(
    search: Optional[str] = None,
    risk_level: Optional[str] = None,
    fraud_type: Optional[str] = None,
    department: Optional[str] = None,
    page: int = 1,
    limit: int = 500,
):
    df = pm.transactions_df
    if df.empty:
        return {"total": 0, "page": page, "limit": limit, "items": []}

    filtered = df.copy()

    if search and isinstance(search, str) and search.strip():
        s = search.strip().lower()
        mask = (
            filtered["transaction_id"].astype(str).str.lower().str.contains(s, na=False)
            | filtered["vendor_name"].astype(str).str.lower().str.contains(s, na=False)
            | filtered["invoice_number"].astype(str).str.lower().str.contains(s, na=False)
            | filtered["po_number"].astype(str).str.lower().str.contains(s, na=False)
        )
        filtered = filtered[mask]

    if risk_level and isinstance(risk_level, str) and risk_level != "ALL":
        filtered = filtered[filtered["risk_level"] == risk_level]

    if fraud_type and isinstance(fraud_type, str) and fraud_type != "ALL":
        filtered = filtered[filtered["fraud_flags"].apply(lambda flags: isinstance(flags, (list, tuple)) and fraud_type in flags)]

    if department and isinstance(department, str) and department != "ALL":
        filtered = filtered[filtered["department"] == department]

    total = len(filtered)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    cols = [c for c in filtered.columns if c != "shap_explanation"]
    page_df = filtered.iloc[start_idx:end_idx][cols].copy()

    # Convert NaN to None for strict JSON compliance
    records = page_df.replace({np.nan: None}).to_dict(orient="records")
    return {"total": total, "page": page, "limit": limit, "items": records}


@app.get("/api/transactions/{transaction_id}")
def get_transaction(transaction_id: str):
    df = pm.transactions_df
    matches = df[df["transaction_id"] == transaction_id]
    if matches.empty:
        raise HTTPException(status_code=404, detail="Transaction not found")
    clean_row = matches.iloc[0].replace({np.nan: None})
    return clean_row.to_dict()


@app.get("/api/transactions/{transaction_id}/shap")
def get_transaction_shap(transaction_id: str):
    df = pm.transactions_df
    matches = df[df["transaction_id"] == transaction_id]
    if matches.empty:
        raise HTTPException(status_code=404, detail="Transaction not found")
    row = matches.iloc[0]
    explanation = row.get("shap_explanation")
    if not explanation or pd.isna(explanation):
        explanation = pm.ml_detector.explain_transaction(row)
    return explanation


@app.get("/api/fraud-stats")
def get_fraud_stats():
    df = pm.transactions_df
    summary = pm.get_summary()
    counts = summary.get("fraud_type_distribution", {})
    
    stats_list = []
    for ftype, count in counts.items():
        sub = df[df["fraud_flags"].apply(lambda flags: ftype in flags)]
        exposure = float(sub["amount"].sum()) if not sub.empty else 0.0
        avg_risk = float(sub["risk_score"].mean()) if not sub.empty else 0.0
        stats_list.append({
            "fraud_type": ftype,
            "count": count,
            "amount_at_risk": round(exposure, 2),
            "avg_risk_score": round(avg_risk, 1),
        })
    return stats_list


@app.get("/api/graph")
def get_graph():
    return pm.graph_data


@app.get("/api/model-metrics")
def get_model_metrics():
    return pm.model_metrics


@app.get("/api/investigations")
def list_investigations():
    return pm.investigations


class WhatIfRequest(BaseModel):
    amount: float
    unit_price: float
    quantity: float
    category: str = "IT Equipment"
    department: str = "IT"
    vendor_age_days: int = 365
    po_amount: float
    gr_amount: Optional[float] = None
    is_new_vendor: bool = False


@app.post("/api/what-if")
def calculate_what_if(req: WhatIfRequest):
    df_base = pm.transactions_df
    # Benchmark stats from current data
    med_amt = float(df_base["amount"].median()) if not df_base.empty else 10000.0
    mad_amt = float((df_base["amount"] - med_amt).abs().median()) if not df_base.empty else 4000.0
    z_score = 0.6745 * (req.amount - med_amt) / max(1.0, mad_amt)

    # 3-way match
    gr_val = req.gr_amount if req.gr_amount is not None else 0.0
    has_gr = req.gr_amount is not None
    discrepancy = abs(req.amount - req.po_amount)
    if has_gr:
        discrepancy = max(discrepancy, abs(req.amount - gr_val))
    else:
        discrepancy = req.amount

    disc_pct = min(100.0, (discrepancy / max(1.0, req.amount)) * 100.0)
    if not has_gr:
        match_status = "MISSING_GR"
    elif disc_pct < 2.0:
        match_status = "MATCHED"
    elif disc_pct < 15.0:
        match_status = "PARTIAL"
    else:
        match_status = "UNMATCHED"

    # Rule score
    rule_score = 0.0
    flags = []
    bench = CATEGORY_PRICE_BENCHMARKS.get(req.category, {"min": 50, "max": 500})
    if req.unit_price > bench["max"] * 1.5:
        rule_score += 40.0
        flags.append("price_inflation")
    if req.vendor_age_days < 30 and req.amount > 15000:
        rule_score += 45.0
        flags.append("ghost_vendor")
    if 9500 <= req.amount < 10000:
        rule_score += 35.0
        flags.append("split_po")
    if not has_gr:
        rule_score += 40.0
        flags.append("fake_shipment")
    rule_score = min(100.0, rule_score)

    # ML Probability estimation
    ml_prob = 0.10
    if flags:
        ml_prob += 0.25 * len(flags)
    if abs(z_score) > 3.0:
        ml_prob += 0.20
    if match_status != "MATCHED":
        ml_prob += 0.25
    ml_prob = min(0.99, max(0.01, ml_prob))

    # Fusion
    match_penalty = 100.0 if match_status == "MISSING_GR" else (70.0 if match_status == "UNMATCHED" else (30.0 if match_status == "PARTIAL" else 0.0))
    stat_score = min(100.0, abs(z_score) * 20.0)
    risk_score = round(
        0.35 * rule_score
        + 0.25 * (ml_prob * 100.0)
        + 0.20 * (30.0 if req.is_new_vendor else 5.0)
        + 0.10 * stat_score
        + 0.10 * match_penalty,
        1
    )
    risk_score = min(100.0, max(0.0, risk_score))
    risk_level = "CRITICAL" if risk_score >= 80 else ("HIGH" if risk_score >= 60 else ("MEDIUM" if risk_score >= 30 else "LOW"))

    # Top SHAP factors
    factors = []
    if req.unit_price > bench["max"]:
        factors.append({"factor": "Unit Price Deviation", "label": f"Unit Price exceeds {req.category} benchmark (${bench['max']})", "impact": round((req.unit_price - bench['max']) / bench['max'] * 25.0, 1)})
    if abs(z_score) > 2.0:
        factors.append({"factor": "Robust Z-Score", "label": f"Deviation from median amount ({z_score:.1f}σ)", "impact": round(abs(z_score) * 6.5, 1)})
    if match_status != "MATCHED":
        factors.append({"factor": "3-Way Match Discrepancy", "label": f"Reconciliation status: {match_status} ({disc_pct:.1f}% variance)", "impact": 28.0 if not has_gr else 15.0})
    if req.vendor_age_days < 30:
        factors.append({"factor": "New Vendor Lifecycle", "label": f"Vendor tenure ({req.vendor_age_days} days) under probationary threshold", "impact": 18.0})

    if not factors:
        factors.append({"factor": "Baseline Tolerance", "label": "All metrics within standard operational tolerances", "impact": -12.0})

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "ml_fraud_prob": round(ml_prob * 100, 1),
        "match_status": match_status,
        "discrepancy_amount": round(discrepancy, 2),
        "discrepancy_pct": round(disc_pct, 1),
        "amount_zscore": round(z_score, 2),
        "detected_flags": flags,
        "top_factors": factors,
    }


@app.get("/api/simulate-stream")
def simulate_stream_event():
    df = pm.transactions_df
    if df.empty:
        raise HTTPException(status_code=503, detail="No base transactions available")
    cols = [c for c in df.columns if c != "shap_explanation"]
    sample = df[cols].sample(1).iloc[0].replace({np.nan: None}).to_dict()
    sample["timestamp"] = datetime.now().isoformat()
    return sample


@app.post("/api/investigations")
def create_investigation_decision(req: InvestigationDecisionRequest):
    record = pm.record_investigation_decision(
        transaction_id=req.transaction_id,
        decision=req.decision,
        auditor=req.auditor,
        notes=req.notes
    )
    return {"status": "success", "record": record}


@app.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        if file.filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))

        # Re-run pipeline
        res = pm.run_pipeline(df, pm.vendors_df)
        return {"status": "success", "result": res}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/reset-data")
def reset_data():
    pm.initialize_default_data()
    return {"status": "success", "message": "Benchmark data regenerated and pipeline executed"}

# Mount frontend build directory if present
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="static")
