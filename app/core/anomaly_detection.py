"""Statistical anomaly detection: Benford's Law, robust Z-score, IQR."""
from __future__ import annotations

from typing import Dict, Any

import numpy as np
import pandas as pd
from scipy import stats

from app.config import BENFORD_EXPECTED


class AnomalyDetector:

    # ------------------------------------------------------------------
    # Benford's Law
    # ------------------------------------------------------------------

    def benford_analysis(self, amounts: pd.Series) -> Dict[str, Any]:
        """Chi-squared test of leading digit frequencies vs Benford expected."""
        amounts = amounts.dropna()
        amounts = amounts[amounts > 0]

        if len(amounts) < 10:
            return {
                "chi2_stat": 0.0,
                "p_value": 1.0,
                "digit_frequencies": {d: 0.0 for d in range(1, 10)},
                "is_anomalous": False,
            }

        leading = amounts.apply(
            lambda x: int(str(abs(round(x, 2))).replace(".", "").lstrip("0")[0])
        )
        total = len(leading)
        observed_counts = {d: (leading == d).sum() for d in range(1, 10)}
        observed_freq = {d: observed_counts[d] / total for d in range(1, 10)}

        expected_counts = np.array([BENFORD_EXPECTED[d] * total for d in range(1, 10)])
        observed_arr = np.array([observed_counts[d] for d in range(1, 10)])

        # Avoid chi2 issues with zero expected
        expected_counts = np.where(expected_counts == 0, 1e-9, expected_counts)
        chi2_stat, p_value = stats.chisquare(observed_arr, f_exp=expected_counts)

        return {
            "chi2_stat": float(round(chi2_stat, 4)),
            "p_value": float(round(p_value, 6)),
            "digit_frequencies": {d: round(observed_freq[d], 4) for d in range(1, 10)},
            "is_anomalous": bool(p_value < 0.05),
        }

    # ------------------------------------------------------------------
    # Robust Z-score (MAD-based)
    # ------------------------------------------------------------------

    def robust_zscore(self, series: pd.Series) -> pd.Series:
        """Median Absolute Deviation Z-score (robust to outliers)."""
        series = series.fillna(series.median())
        median = series.median()
        mad = np.median(np.abs(series - median))
        if mad == 0:
            mad = series.std() or 1.0
        return (series - median) / (1.4826 * mad)

    # ------------------------------------------------------------------
    # IQR outlier detection
    # ------------------------------------------------------------------

    def iqr_outliers(self, series: pd.Series) -> pd.Series:
        """Return boolean mask: True where value is outside [Q1-1.5·IQR, Q3+1.5·IQR]."""
        series = series.fillna(series.median())
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        return (series < lower) | (series > upper)

    # ------------------------------------------------------------------
    # Combined anomaly score
    # ------------------------------------------------------------------

    def detect_all(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run all detectors and add zscore_flag, iqr_flag, benford_flag, anomaly_score."""
        if df.empty:
            return df

        df = df.copy()

        # Amount Z-score
        zscores = self.robust_zscore(df["amount"].fillna(0))
        df["amount_zscore"] = zscores.round(4)
        df["zscore_flag"] = (zscores.abs() > 3.0).astype(int)

        # IQR outlier
        iqr_mask = self.iqr_outliers(df["amount"].fillna(0))
        df["iqr_flag"] = iqr_mask.astype(int)

        # Benford flag per transaction
        benford_result = self.benford_analysis(df["amount"])
        benford_expected_map = BENFORD_EXPECTED

        def _benford_flag(digit: float) -> int:
            if pd.isna(digit):
                return 0
            d = int(digit)
            if d not in benford_expected_map:
                return 0
            expected = benford_expected_map[d]
            # Flag digits with very low expected frequency when overall dist is anomalous
            return 1 if (benford_result["is_anomalous"] and expected < 0.07) else 0

        if "benford_digit" not in df.columns:
            df["benford_digit"] = df["amount"].apply(
                lambda x: int(str(abs(round(x, 2))).replace(".", "").lstrip("0")[0])
                if x > 0 else 1
            )

        df["benford_flag"] = df["benford_digit"].apply(_benford_flag)

        # Combine into 0-1 anomaly score
        df["anomaly_score"] = (
            df["zscore_flag"] * 0.5 + df["iqr_flag"] * 0.3 + df["benford_flag"] * 0.2
        ).clip(0, 1).round(4)

        return df
