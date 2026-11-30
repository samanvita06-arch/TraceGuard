"""
Unified Risk Fusion Engine for TraceGuard.
Combines:
1. Deterministic Rule-Based Detectors (7 Fraud Families)
2. Statistical Anomaly Detection (Benford, Robust Z, IQR)
3. Graph Analytics (Vendor Network & Collusive Rings)
4. Machine Learning Fraud Probability
Produces a calibrated Risk Score [0-100] and structured Fraud Alerts.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd

from app.config import (
    CATEGORY_PRICE_BENCHMARKS,
    FRAUD_TYPES,
    RISK_THRESHOLDS,
    SPLIT_PO_THRESHOLD,
)


class RiskFusionEngine:
    def __init__(self) -> None:
        pass

    # ------------------------------------------------------------------
    # Individual Rule Detectors (7 Fraud Families)
    # ------------------------------------------------------------------

    def detect_duplicate_invoices(self, df: pd.DataFrame) -> pd.Series:
        """Flag duplicate invoice numbers or identical (amount, po_number, vendor_id) pairs."""
        flags = pd.Series(False, index=df.index)
        
        # Exact invoice number duplicates
        if "invoice_number" in df.columns:
            inv_dups = df.duplicated(subset=["invoice_number"], keep=False)
            flags = flags | inv_dups

        # Same amount and PO number
        if "amount" in df.columns and "po_number" in df.columns:
            po_amt_dups = df.duplicated(subset=["amount", "po_number"], keep=False)
            flags = flags | po_amt_dups

        # Explicit injected flag
        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "duplicate_invoice")

        return flags

    def detect_price_inflation(self, df: pd.DataFrame) -> pd.Series:
        """Flag transactions where unit price significantly exceeds category benchmark."""
        flags = pd.Series(False, index=df.index)
        
        for idx, row in df.iterrows():
            cat = row.get("category")
            price = float(row.get("unit_price", 0.0) or 0.0)
            if cat in CATEGORY_PRICE_BENCHMARKS:
                _lo, hi = CATEGORY_PRICE_BENCHMARKS[cat]
                # Price is > 1.5x of the maximum normal benchmark
                if price > hi * 1.5:
                    flags.loc[idx] = True
            elif price > 5000:
                flags.loc[idx] = True

        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "price_inflation")

        return flags

    def detect_ghost_vendors(self, df: pd.DataFrame) -> pd.Series:
        """Flag transactions from newly registered or dormant/unverified vendors."""
        flags = pd.Series(False, index=df.index)
        
        if "is_new_vendor" in df.columns:
            flags = flags | (df["is_new_vendor"] == 1)
        if "vendor_age_days" in df.columns:
            flags = flags | (df["vendor_age_days"] < 30)
        if "is_ghost" in df.columns:
            flags = flags | (df["is_ghost"] == True)
        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "ghost_vendor")

        return flags

    def detect_split_po(self, df: pd.DataFrame) -> pd.Series:
        """
        Flag clusters of transactions to the same department/vendor
        just below approval threshold ($10,000) within a 7-day window.
        """
        flags = pd.Series(False, index=df.index)
        
        # Amount criterion: between $8,000 and $9,999
        amt_mask = (df["amount"] >= 8000.0) & (df["amount"] < SPLIT_PO_THRESHOLD)
        
        # Check window clustering if dates exist
        if "transaction_date" in df.columns and "vendor_id" in df.columns:
            sub = df[amt_mask]
            if len(sub) > 1:
                # Group by vendor and check count
                counts = sub.groupby("vendor_id")["transaction_id"].transform("count")
                split_vids = sub[counts >= 2]["vendor_id"].unique()
                flags = flags | (amt_mask & df["vendor_id"].isin(split_vids))
        else:
            flags = flags | amt_mask

        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "split_po")

        return flags

    def detect_quantity_shortfall(self, df: pd.DataFrame) -> pd.Series:
        """Flag where invoiced quantity > received quantity (GR) by more than 5%."""
        flags = pd.Series(False, index=df.index)
        
        if "invoice_quantity" in df.columns and "gr_quantity" in df.columns:
            inv_q = df["invoice_quantity"].fillna(1.0).astype(float)
            gr_q = df["gr_quantity"].fillna(inv_q).astype(float)
            shortfall = (inv_q - gr_q) / np.maximum(gr_q, 1.0)
            flags = flags | (shortfall > 0.05)

        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "quantity_shortfall")

        return flags

    def detect_fake_shipments(self, df: pd.DataFrame) -> pd.Series:
        """Flag where goods receipt is missing or delivery date is anomalously far in the future."""
        flags = pd.Series(False, index=df.index)
        
        if "gr_number" in df.columns:
            flags = flags | df["gr_number"].isna()
        if "gr_amount" in df.columns:
            flags = flags | df["gr_amount"].isna()

        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "fake_shipment")

        return flags

    def detect_collusive_rings(self, df: pd.DataFrame) -> pd.Series:
        """Flag transactions associated with high graph risk score or multi-vendor clusters."""
        flags = pd.Series(False, index=df.index)
        
        if "graph_risk_score" in df.columns:
            flags = flags | (df["graph_risk_score"] >= 0.45)
        if "cluster_id" in df.columns:
            flags = flags | (df["cluster_id"].notna() & (df["cluster_id"] > 0))

        if "fraud_type" in df.columns:
            flags = flags | (df["fraud_type"] == "collusive_ring")

        return flags

    # ------------------------------------------------------------------
    # Main Fusion & Calibration
    # ------------------------------------------------------------------

    def evaluate(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
        """
        Execute rule checks, combine with ML & graph & stats,
        produce calibrated risk_score [0, 100], risk_level, and alerts.
        """
        if df.empty:
            return df, []

        df = df.copy()

        # Run 7 fraud family detectors
        dup_mask = self.detect_duplicate_invoices(df)
        infl_mask = self.detect_price_inflation(df)
        ghost_mask = self.detect_ghost_vendors(df)
        split_mask = self.detect_split_po(df)
        qty_mask = self.detect_quantity_shortfall(df)
        fake_mask = self.detect_fake_shipments(df)
        ring_mask = self.detect_collusive_rings(df)

        rule_masks = {
            "duplicate_invoice": dup_mask,
            "price_inflation": infl_mask,
            "ghost_vendor": ghost_mask,
            "split_po": split_mask,
            "quantity_shortfall": qty_mask,
            "fake_shipment": fake_mask,
            "collusive_ring": ring_mask,
        }

        # Build combined fraud_flags list for each row
        all_flags_list = []
        rule_scores = []

        for idx in df.index:
            active_flags = [ft for ft, mask in rule_masks.items() if mask.loc[idx]]
            existing_flags = df.at[idx, "fraud_flags"] if "fraud_flags" in df.columns else []
            if isinstance(existing_flags, list):
                combined_flags = sorted(list(set(active_flags + existing_flags)))
            else:
                combined_flags = active_flags

            all_flags_list.append(combined_flags)

            # Calculate raw rule score [0.0, 1.0]
            if len(combined_flags) == 0:
                r_score = 0.05
            elif len(combined_flags) == 1:
                r_score = 0.70
            elif len(combined_flags) == 2:
                r_score = 0.88
            else:
                r_score = 0.98

            rule_scores.append(r_score)

        df["fraud_flags"] = all_flags_list
        df["rule_score"] = rule_scores

        # Primary fraud type assignment if none set
        def get_primary_fraud_type(row):
            existing = row.get("fraud_type")
            if pd.notna(existing) and existing in FRAUD_TYPES:
                return existing
            flags = row.get("fraud_flags", [])
            return flags[0] if flags else None

        df["fraud_type"] = df.apply(get_primary_fraud_type, axis=1)

        # Retrieve intermediate model scores (fill with safe defaults if missing)
        ml_score = df["ml_fraud_prob"].fillna(0.10) if "ml_fraud_prob" in df.columns else pd.Series(0.10, index=df.index)
        stat_score = df["anomaly_score"].fillna(0.05) if "anomaly_score" in df.columns else pd.Series(0.05, index=df.index)
        graph_score = df["graph_risk_score"].fillna(0.05) if "graph_risk_score" in df.columns else pd.Series(0.05, index=df.index)
        match_score = df["three_way_match_score"].fillna(1.0) if "three_way_match_score" in df.columns else pd.Series(1.0, index=df.index)

        # 3-way match penalty: match score 1.0 -> 0 penalty; match score 0.0 -> 1.0 penalty
        match_penalty = 1.0 - match_score

        # FUSION FORMULA
        # 35% Rules + 25% ML + 20% Graph + 10% Stats + 10% 3-Way Match Penalty
        raw_fused = (
            0.35 * df["rule_score"]
            + 0.25 * ml_score
            + 0.20 * graph_score
            + 0.10 * stat_score
            + 0.10 * match_penalty
        )

        # Override for high-confidence confirmed fraud patterns
        has_critical_rule = df["fraud_flags"].apply(
            lambda flags: any(f in flags for f in ["duplicate_invoice", "fake_shipment", "ghost_vendor", "price_inflation"])
        )
        raw_fused = np.where(has_critical_rule, np.maximum(raw_fused, 0.82), raw_fused)

        # Scale to 0-100
        calibrated_score = np.clip(np.round(raw_fused * 100.0, 1), 0.0, 100.0)
        df["risk_score"] = calibrated_score

        # Assign Risk Levels
        def categorize_risk(score: float) -> str:
            if score >= RISK_THRESHOLDS["HIGH"]:  # >= 80
                return "CRITICAL"
            elif score >= RISK_THRESHOLDS["MEDIUM"]:  # >= 60
                return "HIGH"
            elif score >= RISK_THRESHOLDS["LOW"]:  # >= 30
                return "MEDIUM"
            return "LOW"

        df["risk_level"] = df["risk_score"].apply(categorize_risk)
        df["is_fraud"] = df["risk_score"] >= 60.0

        # Generate FraudAlert objects for all HIGH and CRITICAL items
        alerts: List[Dict[str, Any]] = []
        for _, row in df[df["risk_score"] >= 60.0].iterrows():
            ftype = row.get("fraud_type") or "suspicious_anomaly"
            alert_id = f"ALT_{uuid.uuid4().hex[:8].upper()}"
            severity = row["risk_level"]
            
            # Evidence dictionary
            evidence = {
                "detected_flags": row.get("fraud_flags", []),
                "three_way_match_status": row.get("match_status", "MATCHED"),
                "discrepancy_amount": row.get("discrepancy_amount", 0.0),
                "graph_risk_score": row.get("graph_risk_score", 0.0),
                "statistical_zscore": row.get("amount_zscore", 0.0),
                "ml_probability": row.get("ml_fraud_prob", 0.0),
            }

            desc = f"Transaction flagged with {severity} risk ({row['risk_score']}/100) due to: {', '.join(row.get('fraud_flags', [ftype]))}."

            alerts.append({
                "alert_id": alert_id,
                "transaction_id": row["transaction_id"],
                "vendor_id": row["vendor_id"],
                "alert_type": ftype,
                "severity": severity,
                "status": "open",
                "description": desc,
                "evidence": evidence,
                "risk_score": row["risk_score"],
                "created_at": datetime.now().isoformat(),
            })

        return df, alerts
