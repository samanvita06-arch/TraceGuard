"""
Data service layer for TraceGuard Streamlit UI.
Provides a unified bridge:
- Queries the FastAPI backend if active
- Gracefully falls back to the in-process PipelineManager instance
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

# Ensure traceguard root is at the very top of sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
base_dir_str = str(BASE_DIR)
if base_dir_str in sys.path:
    sys.path.remove(base_dir_str)
sys.path.insert(0, base_dir_str)

API_BASE = "http://localhost:8000/api"

# Cache for in-process pipeline
_pipeline_instance: Optional[Any] = None


def _api_get(endpoint: str, params: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    try:
        r = requests.get(f"{API_BASE}{endpoint}", params=params, timeout=1.5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def _api_post(endpoint: str, json_data: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    try:
        r = requests.post(f"{API_BASE}{endpoint}", json=json_data, timeout=2.5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def is_api_online() -> bool:
    """Check if the external FastAPI service is responding."""
    res = _api_get("/health")
    return res is not None and res.get("status") == "healthy"


def get_pipeline():
    """Lazy-load the in-process PipelineManager."""
    global _pipeline_instance
    if _pipeline_instance is None:
        from app.core.pipeline import PipelineManager
        _pipeline_instance = PipelineManager.get_instance()
    return _pipeline_instance


def get_summary() -> Dict[str, Any]:
    api_res = _api_get("/summary")
    if api_res:
        return api_res
    return get_pipeline().get_summary()


def get_transactions(
    search: Optional[str] = None,
    risk_level: Optional[str] = None,
    fraud_type: Optional[str] = None,
    department: Optional[str] = None,
    page: int = 1,
    limit: int = 500,
) -> Dict[str, Any]:
    params = {}
    if search:
        params["search"] = search
    if risk_level:
        params["risk_level"] = risk_level
    if fraud_type:
        params["fraud_type"] = fraud_type
    if department:
        params["department"] = department
    params["page"] = page
    params["limit"] = limit

    api_res = _api_get("/transactions", params=params)
    if api_res:
        return api_res

    # In-process query
    pm = get_pipeline()
    df = pm.transactions_df
    if df.empty:
        return {"total": 0, "page": page, "limit": limit, "items": []}

    filtered = df.copy()
    if search:
        s = search.lower()
        mask = (
            filtered["transaction_id"].str.lower().str.contains(s, na=False)
            | filtered["vendor_name"].str.lower().str.contains(s, na=False)
            | filtered["invoice_number"].str.lower().str.contains(s, na=False)
            | filtered["po_number"].str.lower().str.contains(s, na=False)
        )
        filtered = filtered[mask]

    if risk_level and risk_level != "ALL":
        filtered = filtered[filtered["risk_level"] == risk_level]

    if fraud_type and fraud_type != "ALL":
        filtered = filtered[filtered["fraud_flags"].apply(lambda flags: fraud_type in flags)]

    if department and department != "ALL":
        filtered = filtered[filtered["department"] == department]

    total = len(filtered)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    page_df = filtered.iloc[start_idx:end_idx]

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": page_df.to_dict(orient="records")
    }


def get_transaction_detail(transaction_id: str) -> Optional[Dict[str, Any]]:
    api_res = _api_get(f"/transactions/{transaction_id}")
    if api_res:
        return api_res

    pm = get_pipeline()
    matches = pm.transactions_df[pm.transactions_df["transaction_id"] == transaction_id]
    if not matches.empty:
        return matches.iloc[0].to_dict()
    return None


def get_transaction_shap(transaction_id: str) -> Optional[Dict[str, Any]]:
    api_res = _api_get(f"/transactions/{transaction_id}/shap")
    if api_res:
        return api_res

    pm = get_pipeline()
    matches = pm.transactions_df[pm.transactions_df["transaction_id"] == transaction_id]
    if not matches.empty:
        row = matches.iloc[0]
        expl = row.get("shap_explanation")
        if not expl or not isinstance(expl, dict):
            expl = pm.ml_detector.explain_transaction(row)
        return expl
    return None


def get_fraud_stats() -> List[Dict[str, Any]]:
    api_res = _api_get("/fraud-stats")
    if api_res:
        return api_res

    pm = get_pipeline()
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


def get_graph_data() -> Dict[str, Any]:
    api_res = _api_get("/graph")
    if api_res:
        return api_res
    return get_pipeline().graph_data


def get_model_metrics() -> Dict[str, Any]:
    api_res = _api_get("/model-metrics")
    if api_res:
        return api_res
    return get_pipeline().model_metrics


def get_investigations() -> List[Dict[str, Any]]:
    api_res = _api_get("/investigations")
    if api_res:
        return api_res
    return get_pipeline().investigations


def record_investigation_decision(transaction_id: str, decision: str, auditor: str, notes: str) -> Dict[str, Any]:
    payload = {
        "transaction_id": transaction_id,
        "decision": decision,
        "auditor": auditor,
        "notes": notes,
    }
    api_res = _api_post("/investigations", json_data=payload)
    if api_res and "record" in api_res:
        return api_res["record"]

    return get_pipeline().record_investigation_decision(transaction_id, decision, auditor, notes)


def reset_benchmark_data() -> Dict[str, Any]:
    api_res = _api_post("/reset-data")
    if api_res:
        return api_res
    get_pipeline().initialize_default_data()
    return {"status": "success", "message": "Regenerated benchmark dataset"}
