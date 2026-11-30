"""Three-Way Match engine: PO ↔ GR ↔ Invoice reconciliation."""
from __future__ import annotations

import pandas as pd
import numpy as np


class ThreeWayMatcher:
    TOLERANCE = 0.02  # 2 % tolerance for MATCHED status

    def match(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add match_status, discrepancy_amount, discrepancy_pct, three_way_match_score to df."""
        if df.empty:
            return df

        df = df.copy()

        # Ensure required columns exist with defaults
        for col, default in [("po_amount", 0.0), ("gr_amount", None), ("invoice_amount", 0.0)]:
            if col not in df.columns:
                df[col] = default

        def _match_row(row: pd.Series) -> pd.Series:
            po = float(row.get("po_amount", 0) or 0)
            gr = row.get("gr_amount")
            inv = float(row.get("invoice_amount", 0) or 0)

            if gr is None or (isinstance(gr, float) and np.isnan(gr)):
                # No goods receipt record
                discrepancy = inv - po if po > 0 else inv
                pct = (discrepancy / po * 100) if po > 0 else 100.0
                return pd.Series({
                    "match_status": "UNMATCHED",
                    "discrepancy_amount": round(discrepancy, 2),
                    "discrepancy_pct": round(pct, 2),
                    "three_way_match_score": 0.0,
                })

            gr = float(gr)
            reference = min(po, gr)
            discrepancy = inv - reference
            pct = abs(discrepancy / reference * 100) if reference > 0 else 0.0

            if pct <= self.TOLERANCE * 100:
                status = "MATCHED"
                score = 1.0
            elif inv > reference:
                status = "PARTIAL"
                score = max(0.0, 1.0 - pct / 100)
            else:
                status = "PARTIAL"
                score = max(0.0, 1.0 - pct / 200)

            return pd.Series({
                "match_status": status,
                "discrepancy_amount": round(discrepancy, 2),
                "discrepancy_pct": round(pct, 2),
                "three_way_match_score": round(min(1.0, max(0.0, score)), 4),
            })

        match_results = df.apply(_match_row, axis=1)
        df["match_status"] = match_results["match_status"]
        df["discrepancy_amount"] = match_results["discrepancy_amount"]
        df["discrepancy_pct"] = match_results["discrepancy_pct"]
        df["three_way_match_score"] = match_results["three_way_match_score"]

        return df
