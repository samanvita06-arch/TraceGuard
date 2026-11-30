from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict


# ── Vendor ────────────────────────────────────────────────────────────────────

class VendorBase(BaseModel):
    vendor_id: str
    vendor_name: str
    address: Optional[str] = None
    bank_account: Optional[str] = None
    contact_email: Optional[str] = None
    registration_date: Optional[datetime] = None
    risk_level: str = "LOW"
    is_ghost: bool = False
    cluster_id: Optional[int] = None
    centrality_score: float = 0.0
    total_transactions: int = 0
    total_amount: float = 0.0


class VendorResponse(VendorBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: Optional[datetime] = None


# ── Transaction ───────────────────────────────────────────────────────────────

class TransactionBase(BaseModel):
    transaction_id: str
    invoice_number: Optional[str] = None
    po_number: Optional[str] = None
    gr_number: Optional[str] = None
    vendor_id: str
    vendor_name: str
    department: Optional[str] = None
    category: Optional[str] = None
    amount: float = 0.0
    po_amount: float = 0.0
    gr_amount: Optional[float] = None
    invoice_amount: float = 0.0
    unit_price: float = 0.0
    quantity: float = 1.0
    invoice_quantity: float = 1.0
    gr_quantity: Optional[float] = None
    transaction_date: Optional[datetime] = None
    po_date: Optional[datetime] = None
    delivery_date: Optional[datetime] = None
    payment_date: Optional[datetime] = None


class TransactionResponse(TransactionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_fraud: bool = False
    fraud_type: Optional[str] = None
    fraud_flags: List[str] = []
    risk_score: float = 0.0
    risk_level: str = "LOW"
    benford_digit: Optional[int] = None
    match_status: str = "MATCHED"
    three_way_match_score: float = 1.0
    discrepancy_amount: float = 0.0
    discrepancy_pct: float = 0.0
    ml_fraud_prob: float = 0.0
    anomaly_score: float = 0.0
    graph_risk_score: float = 0.0
    shap_explanation: Optional[Dict[str, Any]] = None
    is_round_number: bool = False
    vendor_age_days: int = 365
    amount_zscore: float = 0.0
    created_at: Optional[datetime] = None


class TransactionList(BaseModel):
    total: int
    page: int
    limit: int
    items: List[TransactionResponse]


# ── FraudAlert ────────────────────────────────────────────────────────────────

class FraudAlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alert_id: str
    transaction_id: Optional[str] = None
    vendor_id: Optional[str] = None
    alert_type: Optional[str] = None
    severity: str = "MEDIUM"
    status: str = "open"
    description: Optional[str] = None
    evidence: Dict[str, Any] = {}
    risk_score: float = 0.0
    shap_explanation: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    notes: Optional[str] = None


class FraudAlertList(BaseModel):
    total: int
    items: List[FraudAlertResponse]


# ── Analytics / Dashboard ─────────────────────────────────────────────────────

class RiskDistribution(BaseModel):
    LOW: int = 0
    MEDIUM: int = 0
    HIGH: int = 0
    CRITICAL: int = 0


class BenfordEntry(BaseModel):
    digit: int
    expected: float
    observed: float


class TimelineEntry(BaseModel):
    date: str
    total: int
    flagged: int


class DashboardMetrics(BaseModel):
    total_transactions: int
    flagged_count: int
    fraud_rate: float
    total_risk_amount: float
    risk_distribution: RiskDistribution
    fraud_type_distribution: Dict[str, int]
    benford_data: List[BenfordEntry]
    timeline_data: List[TimelineEntry]


class MLMetrics(BaseModel):
    precision: float
    recall: float
    f1: float
    auc_pr: float
    precision_at_k: float
    confusion_matrix: List[List[int]]
    feature_importance: Dict[str, float]


class GraphData(BaseModel):
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    clusters: List[Dict[str, Any]]


# ── Investigation ─────────────────────────────────────────────────────────────

class InvestigationCreate(BaseModel):
    decision: str
    notes: Optional[str] = None
    assigned_to: Optional[str] = None


class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    investigation_id: str
    alert_id: str
    transaction_id: Optional[str] = None
    status: str
    decision: Optional[str] = None
    notes: Optional[str] = None
    assigned_to: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ── Upload ────────────────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    success: bool
    rows_processed: int
    fraud_detected: int
    message: str
