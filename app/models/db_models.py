from sqlalchemy import (
    Column, String, Float, Boolean, Integer, DateTime, Text, JSON
)
from sqlalchemy.sql import func
from app.database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True, nullable=False)
    invoice_number = Column(String, index=True)
    po_number = Column(String, index=True)
    gr_number = Column(String, nullable=True)

    vendor_id = Column(String, index=True)
    vendor_name = Column(String)
    department = Column(String)
    category = Column(String)

    # Amounts
    amount = Column(Float, default=0.0)
    po_amount = Column(Float, default=0.0)
    gr_amount = Column(Float, nullable=True)
    invoice_amount = Column(Float, default=0.0)
    unit_price = Column(Float, default=0.0)
    quantity = Column(Float, default=1.0)
    invoice_quantity = Column(Float, default=1.0)
    gr_quantity = Column(Float, nullable=True)

    # Dates
    transaction_date = Column(DateTime)
    po_date = Column(DateTime, nullable=True)
    delivery_date = Column(DateTime, nullable=True)
    payment_date = Column(DateTime, nullable=True)

    # Fraud / risk fields
    is_fraud = Column(Boolean, default=False)
    fraud_type = Column(String, nullable=True)
    fraud_flags = Column(JSON, default=list)
    risk_score = Column(Float, default=0.0)
    risk_level = Column(String, default="LOW")

    # Analysis scores
    benford_digit = Column(Integer, nullable=True)
    match_status = Column(String, default="MATCHED")
    three_way_match_score = Column(Float, default=1.0)
    discrepancy_amount = Column(Float, default=0.0)
    discrepancy_pct = Column(Float, default=0.0)
    ml_fraud_prob = Column(Float, default=0.0)
    anomaly_score = Column(Float, default=0.0)
    graph_risk_score = Column(Float, default=0.0)
    shap_explanation = Column(JSON, nullable=True)

    # Misc
    is_round_number = Column(Boolean, default=False)
    vendor_age_days = Column(Integer, default=365)
    transaction_hour = Column(Integer, default=9)
    is_new_vendor = Column(Boolean, default=False)
    amount_zscore = Column(Float, default=0.0)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(String, unique=True, index=True, nullable=False)
    vendor_name = Column(String)
    address = Column(String)
    bank_account = Column(String)
    contact_email = Column(String)
    registration_date = Column(DateTime)
    risk_level = Column(String, default="LOW")
    is_ghost = Column(Boolean, default=False)
    cluster_id = Column(Integer, nullable=True)
    centrality_score = Column(Float, default=0.0)
    total_transactions = Column(Integer, default=0)
    total_amount = Column(Float, default=0.0)

    created_at = Column(DateTime, server_default=func.now())


class FraudAlert(Base):
    __tablename__ = "fraud_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String, unique=True, index=True, nullable=False)
    transaction_id = Column(String, index=True)
    vendor_id = Column(String, index=True)
    alert_type = Column(String)
    severity = Column(String, default="MEDIUM")
    status = Column(String, default="open")
    description = Column(Text)
    evidence = Column(JSON, default=dict)
    risk_score = Column(Float, default=0.0)
    shap_explanation = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    resolved_at = Column(DateTime, nullable=True)
    assigned_to = Column(String, nullable=True)
    notes = Column(Text, nullable=True)


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Integer, primary_key=True, index=True)
    investigation_id = Column(String, unique=True, index=True)
    alert_id = Column(String, index=True)
    transaction_id = Column(String, index=True)
    status = Column(String, default="pending")
    decision = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    assigned_to = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
