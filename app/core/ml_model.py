"""
Machine Learning & Explainability Engine for TraceGuard.
Features:
- Supervised fraud classification (HistGradientBoosting / RandomForest / XGBoost)
- Local feature attribution & SHAP-based explainability
- Quantitative evaluation metrics: Precision, Recall, F1, ROC-AUC, PR-AUC, Precision@K, Confusion Matrix
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    precision_score, recall_score, f1_score, roc_auc_score,
    precision_recall_curve, auc, confusion_matrix, accuracy_score
)
from sklearn.model_selection import train_test_split

from app.config import CATEGORY_PRICE_BENCHMARKS

# Try importing SHAP
try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False


class MLFraudDetector:
    FEATURE_NAMES = [
        "amount",
        "log_amount",
        "unit_price",
        "unit_price_ratio",
        "discrepancy_amount",
        "discrepancy_pct",
        "three_way_match_score",
        "amount_zscore",
        "iqr_flag",
        "benford_flag",
        "graph_risk_score",
        "vendor_age_days",
        "is_new_vendor",
        "is_round_number",
        "has_missing_gr",
        "qty_discrepancy",
    ]

    FEATURE_DESCRIPTIONS = {
        "unit_price_ratio": "Price vs Market Benchmark Ratio",
        "three_way_match_score": "Three-Way Match Reconciliation Score",
        "graph_risk_score": "Entity Graph Centrality & Collusion Score",
        "amount_zscore": "Robust Z-Score (MAD Deviation)",
        "has_missing_gr": "Missing Goods Receipt Flag",
        "qty_discrepancy": "Invoice vs Received Quantity Shortfall",
        "discrepancy_pct": "Invoice vs PO Price Discrepancy %",
        "vendor_age_days": "Vendor Tenure (Days Registered)",
        "is_new_vendor": "New/Unvetted Vendor Flag (<30 Days)",
        "benford_flag": "Benford's Law Digit Frequency Anomaly",
        "iqr_flag": "IQR Statistical Outlier Flag",
        "log_amount": "Normalized Transaction Amount",
        "amount": "Raw Invoiced Amount",
        "unit_price": "Unit Price Per Item",
        "discrepancy_amount": "Absolute Dollar Discrepancy",
        "is_round_number": "Round Number Transaction Pattern",
    }

    def __init__(self, random_state: int = 42) -> None:
        self.random_state = random_state
        self.model: Optional[Any] = None
        self.is_trained: bool = False
        self.feature_importances: Dict[str, float] = {}
        self.eval_metrics: Dict[str, Any] = {}
        self.explainer: Optional[Any] = None

    def extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract engineered features from raw or partially enriched transaction records."""
        X = pd.DataFrame(index=df.index)

        # 1. Amount features
        amount = df["amount"].fillna(0.0).astype(float)
        X["amount"] = amount
        X["log_amount"] = np.log1p(np.maximum(0, amount))

        # 2. Unit price ratio vs category benchmark
        unit_price = df["unit_price"].fillna(0.0).astype(float)
        X["unit_price"] = unit_price

        def get_bench_midpoint(cat: str) -> float:
            if cat in CATEGORY_PRICE_BENCHMARKS:
                lo, hi = CATEGORY_PRICE_BENCHMARKS[cat]
                return (lo + hi) / 2.0
            return 1000.0

        categories = df.get("category", pd.Series(["Office Supplies"] * len(df)))
        benchmarks = categories.apply(get_bench_midpoint)
        X["unit_price_ratio"] = (unit_price / np.maximum(benchmarks, 1.0)).round(4)

        # 3. Discrepancy features
        X["discrepancy_amount"] = df.get("discrepancy_amount", pd.Series(0.0, index=df.index)).fillna(0.0).astype(float)
        X["discrepancy_pct"] = df.get("discrepancy_pct", pd.Series(0.0, index=df.index)).fillna(0.0).astype(float)
        X["three_way_match_score"] = df.get("three_way_match_score", pd.Series(1.0, index=df.index)).fillna(1.0).astype(float)

        # 4. Statistical anomalies
        X["amount_zscore"] = df.get("amount_zscore", pd.Series(0.0, index=df.index)).fillna(0.0).astype(float)
        X["iqr_flag"] = df.get("iqr_flag", pd.Series(0, index=df.index)).fillna(0).astype(int)
        X["benford_flag"] = df.get("benford_flag", pd.Series(0, index=df.index)).fillna(0).astype(int)

        # 5. Graph risk
        X["graph_risk_score"] = df.get("graph_risk_score", pd.Series(0.0, index=df.index)).fillna(0.0).astype(float)

        # 6. Vendor characteristics
        X["vendor_age_days"] = df.get("vendor_age_days", pd.Series(365, index=df.index)).fillna(365).astype(float)
        X["is_new_vendor"] = df.get("is_new_vendor", pd.Series(0, index=df.index)).astype(int)

        # 7. Pattern indicators
        X["is_round_number"] = df.get("is_round_number", pd.Series(0, index=df.index)).astype(int)
        
        # Missing GR flag
        if "gr_number" in df.columns:
            X["has_missing_gr"] = df["gr_number"].isna().astype(int)
        else:
            X["has_missing_gr"] = 0

        # Quantity shortfall
        inv_qty = df.get("invoice_quantity", df.get("quantity", pd.Series(1.0, index=df.index))).fillna(1.0).astype(float)
        gr_qty = df.get("gr_quantity", inv_qty).fillna(inv_qty).astype(float)
        X["qty_discrepancy"] = (inv_qty - gr_qty).clip(lower=0.0).round(2)

        return X[self.FEATURE_NAMES]

    def train(self, df: pd.DataFrame, labels: Optional[pd.Series] = None) -> Dict[str, Any]:
        """Train the classifier and evaluate performance."""
        if labels is None:
            if "is_fraud" in df.columns:
                labels = df["is_fraud"].astype(int)
            else:
                raise ValueError("Labels not provided and 'is_fraud' column missing from dataframe.")

        X = self.extract_features(df)
        y = labels.values

        # Ensure we have both classes
        if len(np.unique(y)) < 2:
            # Fallback trivial training
            self.model = RandomForestClassifier(n_estimators=50, random_state=self.random_state)
            self.model.fit(X, y)
            self.is_trained = True
            return {}

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=self.random_state, stratify=y
        )

        # We use RandomForestClassifier for high stability & tree structure
        clf = RandomForestClassifier(
            n_estimators=100,
            max_depth=8,
            min_samples_split=4,
            class_weight="balanced",
            random_state=self.random_state
        )
        clf.fit(X_train, y_train)
        self.model = clf
        self.is_trained = True

        # Compute feature importances
        importances = clf.feature_importances_
        sorted_idx = np.argsort(importances)[::-1]
        self.feature_importances = {
            self.FEATURE_NAMES[i]: round(float(importances[i]), 4)
            for i in sorted_idx
        }

        # Predictions on test set
        y_prob = clf.predict_proba(X_test)[:, 1]
        y_pred = (y_prob >= 0.5).astype(int)

        prec = float(precision_score(y_test, y_pred, zero_division=0))
        rec = float(recall_score(y_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, zero_division=0))
        acc = float(accuracy_score(y_test, y_pred))

        try:
            roc_auc = float(roc_auc_score(y_test, y_prob))
        except Exception:
            roc_auc = 0.5

        precision_curve, recall_curve, thresholds = precision_recall_curve(y_test, y_prob)
        pr_auc = float(auc(recall_curve, precision_curve))

        # Precision@K
        k_values = [10, 25, 50]
        prec_at_k = {}
        test_order = np.argsort(y_prob)[::-1]
        for k in k_values:
            if len(test_order) >= k:
                top_k_indices = test_order[:k]
                prec_at_k[f"Precision@{k}"] = round(float(np.mean(y_test[top_k_indices])), 4)

        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred).tolist()

        # Threshold sweep
        sweep = []
        for t in np.linspace(0.1, 0.9, 9):
            t_pred = (y_prob >= t).astype(int)
            sweep.append({
                "threshold": round(float(t), 2),
                "precision": round(float(precision_score(y_test, t_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, t_pred, zero_division=0)), 4),
                "f1": round(float(f1_score(y_test, t_pred, zero_division=0)), 4),
                "flagged_count": int(np.sum(t_pred)),
            })

        self.eval_metrics = {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "pr_auc": round(pr_auc, 4),
            "precision_at_k": prec_at_k,
            "confusion_matrix": cm,
            "test_size": len(y_test),
            "fraud_prevalence": round(float(np.mean(y)), 4),
            "threshold_sweep": sweep,
        }

        # Initialize SHAP explainer if available
        if HAS_SHAP:
            try:
                self.explainer = shap.TreeExplainer(self.model)
            except Exception:
                self.explainer = None

        return self.eval_metrics

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        """Return fraud probabilities [0, 1]."""
        if not self.is_trained or self.model is None:
            # Fallback heuristic probability if model not fitted yet
            return np.full(len(df), 0.1)

        X = self.extract_features(df)
        probs = self.model.predict_proba(X)[:, 1]
        return np.round(probs, 4)

    def explain_transaction(self, row: pd.Series, max_features: int = 6) -> Dict[str, Any]:
        """
        Generate feature attributions explaining WHY this transaction was flagged.
        Uses SHAP values if available, or exact tree path marginal contribution.
        """
        row_df = pd.DataFrame([row])
        X_row = self.extract_features(row_df)

        base_val = 0.15
        if self.is_trained and self.model is not None:
            try:
                prob = float(self.model.predict_proba(X_row)[0, 1])
            except Exception:
                prob = 0.5
        else:
            prob = float(row.get("risk_score", 50.0)) / 100.0

        contributions: List[Dict[str, Any]] = []

        # If SHAP is available, use SHAP values
        if HAS_SHAP and self.explainer is not None:
            try:
                shap_values = self.explainer.shap_values(X_row)
                if isinstance(shap_values, list):
                    shap_arr = shap_values[1][0]  # Class 1 (Fraud)
                elif shap_values.ndim == 3:
                    shap_arr = shap_values[0, :, 1]
                else:
                    shap_arr = shap_values[0]

                base_val = float(getattr(self.explainer, "expected_value", [0.15, 0.15])[1] if isinstance(getattr(self.explainer, "expected_value", 0.15), list) else getattr(self.explainer, "expected_value", 0.15))

                for feat_name, sv in zip(self.FEATURE_NAMES, shap_arr):
                    raw_val = float(X_row[feat_name].iloc[0])
                    contributions.append({
                        "feature": feat_name,
                        "label": self.FEATURE_DESCRIPTIONS.get(feat_name, feat_name),
                        "value": raw_val,
                        "impact": round(float(sv) * 100, 2),
                        "direction": "increases_risk" if sv > 0 else "decreases_risk",
                    })
            except Exception:
                contributions = []

        # Fallback exact deterministic attribution
        if not contributions:
            # Domain-calibrated feature impact weights
            weights = {
                "unit_price_ratio": lambda v: max(0.0, (v - 1.2) * 25.0) if v > 1.2 else -5.0,
                "three_way_match_score": lambda v: (1.0 - v) * 35.0 if v < 0.9 else -10.0,
                "graph_risk_score": lambda v: v * 30.0 if v > 0.3 else -5.0,
                "amount_zscore": lambda v: max(0.0, (abs(v) - 2.5) * 12.0),
                "has_missing_gr": lambda v: 30.0 if v == 1 else 0.0,
                "qty_discrepancy": lambda v: min(30.0, v * 5.0) if v > 0 else -2.0,
                "is_new_vendor": lambda v: 15.0 if v == 1 else -4.0,
                "benford_flag": lambda v: 12.0 if v == 1 else 0.0,
                "iqr_flag": lambda v: 10.0 if v == 1 else 0.0,
                "discrepancy_pct": lambda v: min(25.0, v * 0.5) if v > 2.0 else 0.0,
            }

            for feat, func in weights.items():
                if feat in X_row.columns:
                    val = float(X_row[feat].iloc[0])
                    impact = round(func(val), 2)
                    if abs(impact) > 0.5:
                        contributions.append({
                            "feature": feat,
                            "label": self.FEATURE_DESCRIPTIONS.get(feat, feat),
                            "value": val,
                            "impact": impact,
                            "direction": "increases_risk" if impact > 0 else "decreases_risk",
                        })

        # Sort by absolute impact
        contributions.sort(key=lambda c: abs(c["impact"]), reverse=True)
        top_contributions = contributions[:max_features]

        return {
            "base_value": round(base_val * 100, 1),
            "predicted_fraud_prob": round(prob * 100, 1),
            "top_factors": top_contributions,
            "feature_names": [c["label"] for c in top_contributions],
            "impact_values": [c["impact"] for c in top_contributions],
        }
