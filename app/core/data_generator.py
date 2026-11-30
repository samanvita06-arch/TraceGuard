"""
Synthetic supply-chain data generator.
Produces 500 transactions across 50 vendors with 7 injected fraud patterns.
"""
from __future__ import annotations

import json
import random
import uuid
from datetime import datetime, timedelta
from typing import Tuple

import numpy as np
import pandas as pd

from app.config import CATEGORY_PRICE_BENCHMARKS, FRAUD_TYPES, SPLIT_PO_THRESHOLD


class DataGenerator:
    DEPARTMENTS = ["Procurement", "Operations", "IT", "Finance", "Logistics", "HR", "R&D"]
    CATEGORIES = list(CATEGORY_PRICE_BENCHMARKS.keys())
    BANK_POOLS = [f"BANK{i:04d}" for i in range(1, 35)]
    ADDRESS_POOL = [
        "12 Main St", "45 Oak Ave", "88 Elm Blvd", "203 Pine Rd",
        "17 Maple Dr", "56 Cedar Ln", "91 Birch Way", "34 Walnut Ct",
        "72 Spruce Pl", "29 Ash St",
    ]
    DOMAIN_POOL = ["gmail.com", "yahoo.com", "outlook.com", "corp.net", "biz.org"]

    def __init__(self, seed: int = 42) -> None:
        np.random.seed(seed)
        random.seed(seed)
        self._base_date = datetime(2024, 1, 1)

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def generate(self, n_transactions: int = 500) -> Tuple[pd.DataFrame, pd.DataFrame]:
        vendors_df = self._generate_vendors(50)
        transactions_df = self._generate_transactions(n_transactions, vendors_df)
        transactions_df = self._inject_fraud(transactions_df, vendors_df)
        transactions_df["benford_digit"] = transactions_df["amount"].apply(
            lambda x: int(str(abs(round(x, 2))).replace(".", "").lstrip("0")[0])
            if x > 0
            else 1
        )
        transactions_df["is_round_number"] = transactions_df["amount"].apply(
            lambda x: x % 1000 == 0
        )
        transactions_df["transaction_hour"] = transactions_df["transaction_date"].apply(
            lambda d: d.hour if isinstance(d, datetime) else 9
        )
        return transactions_df, vendors_df

    # ------------------------------------------------------------------
    # Vendor generation
    # ------------------------------------------------------------------

    def _generate_vendors(self, n: int = 50) -> pd.DataFrame:
        rows = []
        for i in range(n):
            reg_date = self._base_date - timedelta(days=random.randint(60, 1825))
            is_ghost = i >= 40  # last 10 vendors are ghost/suspicious
            if is_ghost:
                reg_date = self._base_date + timedelta(days=random.randint(-28, -1))
            domain = random.choice(self.DOMAIN_POOL)
            rows.append(
                {
                    "vendor_id": f"V{i+1:03d}",
                    "vendor_name": f"Vendor {chr(65 + i % 26)}{i // 26 + 1} {'Corp' if i % 3 == 0 else 'Ltd' if i % 3 == 1 else 'Inc'}",
                    "address": random.choice(self.ADDRESS_POOL),
                    "bank_account": random.choice(self.BANK_POOLS),
                    "contact_email": f"contact{i+1}@{domain}",
                    "registration_date": reg_date,
                    "risk_level": "HIGH" if is_ghost else "LOW",
                    "is_ghost": is_ghost,
                    "cluster_id": None,
                    "centrality_score": 0.0,
                    "total_transactions": 0,
                    "total_amount": 0.0,
                }
            )
        df = pd.DataFrame(rows)
        # Create collusive rings: 4 clusters × 3 vendors, sharing bank accounts / addresses
        ring_vendors = df[~df["is_ghost"]].sample(12, random_state=42).index.tolist()
        for ring_idx, chunk in enumerate([ring_vendors[i * 3:(i + 1) * 3] for i in range(4)]):
            shared_bank = self.BANK_POOLS[ring_idx]
            shared_addr = self.ADDRESS_POOL[ring_idx]
            for vidx in chunk:
                df.at[vidx, "bank_account"] = shared_bank
                df.at[vidx, "address"] = shared_addr
                df.at[vidx, "cluster_id"] = ring_idx + 1
        return df

    # ------------------------------------------------------------------
    # Transaction generation
    # ------------------------------------------------------------------

    def _generate_transactions(self, n: int, vendors_df: pd.DataFrame) -> pd.DataFrame:
        rows = []
        normal_vendors = vendors_df[~vendors_df["is_ghost"]]["vendor_id"].tolist()
        all_vendors = vendors_df["vendor_id"].tolist()

        for i in range(n):
            category = random.choice(self.CATEGORIES)
            price_lo, price_hi = CATEGORY_PRICE_BENCHMARKS[category]
            unit_price = round(random.uniform(price_lo, price_hi), 2)
            quantity = random.randint(1, 20)
            amount = round(unit_price * quantity, 2)
            po_amount = amount
            gr_amount = amount
            invoice_amount = amount

            vendor_id = random.choice(normal_vendors if random.random() < 0.8 else all_vendors)
            vendor_row = vendors_df[vendors_df["vendor_id"] == vendor_id].iloc[0]
            txn_date = self._base_date + timedelta(days=random.randint(0, 364), hours=random.randint(8, 18))
            po_date = txn_date - timedelta(days=random.randint(1, 10))
            delivery_date = txn_date + timedelta(days=random.randint(1, 14))
            payment_date = txn_date + timedelta(days=random.randint(14, 45))
            vendor_age = (txn_date - vendor_row["registration_date"]).days

            rows.append(
                {
                    "transaction_id": f"TXN{i+1:05d}",
                    "invoice_number": f"INV{random.randint(100000, 999999)}",
                    "po_number": f"PO{random.randint(10000, 99999)}",
                    "gr_number": f"GR{random.randint(100000, 999999)}",
                    "vendor_id": vendor_id,
                    "vendor_name": vendor_row["vendor_name"],
                    "department": random.choice(self.DEPARTMENTS),
                    "category": category,
                    "amount": amount,
                    "po_amount": po_amount,
                    "gr_amount": gr_amount,
                    "invoice_amount": invoice_amount,
                    "unit_price": unit_price,
                    "quantity": quantity,
                    "invoice_quantity": float(quantity),
                    "gr_quantity": float(quantity),
                    "transaction_date": txn_date,
                    "po_date": po_date,
                    "delivery_date": delivery_date,
                    "payment_date": payment_date,
                    "is_fraud": False,
                    "fraud_type": None,
                    "fraud_flags": [],
                    "vendor_age_days": max(0, vendor_age),
                    "is_new_vendor": vendor_age < 30,
                }
            )
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------
    # Fraud injection
    # ------------------------------------------------------------------

    def _inject_fraud(self, df: pd.DataFrame, vendors_df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["fraud_flags"] = df["fraud_flags"].apply(lambda x: list(x))

        # 1. Duplicate invoices (15 copies with typo vendor names)
        dup_idxs = df.sample(15, random_state=1).index.tolist()
        dup_rows = []
        for idx in dup_idxs:
            row = df.loc[idx].to_dict()
            row["transaction_id"] = f"TXN_DUP_{uuid.uuid4().hex[:6].upper()}"
            original_name = row["vendor_name"]
            row["vendor_name"] = original_name[:-1] + ("s" if not original_name.endswith("s") else "")
            row["transaction_date"] = row["transaction_date"] + timedelta(days=random.randint(1, 29))
            row["is_fraud"] = True
            row["fraud_type"] = "duplicate_invoice"
            row["fraud_flags"] = ["duplicate_invoice"]
            dup_rows.append(row)
        df = pd.concat([df, pd.DataFrame(dup_rows)], ignore_index=True)

        # 2. Price inflation (20 transactions — multiply unit_price × 2.5–4)
        inflation_idxs = df[~df["is_fraud"]].sample(20, random_state=2).index.tolist()
        for idx in inflation_idxs:
            multiplier = round(random.uniform(2.5, 4.0), 2)
            orig_price = df.at[idx, "unit_price"]
            df.at[idx, "unit_price"] = round(orig_price * multiplier, 2)
            new_amount = round(df.at[idx, "unit_price"] * df.at[idx, "quantity"], 2)
            df.at[idx, "amount"] = new_amount
            df.at[idx, "invoice_amount"] = new_amount
            df.at[idx, "is_fraud"] = True
            df.at[idx, "fraud_type"] = "price_inflation"
            df.at[idx, "fraud_flags"] = df.at[idx, "fraud_flags"] + ["price_inflation"]

        # 3. Ghost vendor transactions (8 ghost vendors)
        ghost_vids = vendors_df[vendors_df["is_ghost"]]["vendor_id"].tolist()[:8]
        ghost_txns = df[df["vendor_id"].isin(ghost_vids)].index.tolist()
        for idx in ghost_txns:
            df.at[idx, "is_fraud"] = True
            df.at[idx, "fraud_type"] = df.at[idx, "fraud_type"] or "ghost_vendor"
            flags = df.at[idx, "fraud_flags"]
            if "ghost_vendor" not in flags:
                df.at[idx, "fraud_flags"] = flags + ["ghost_vendor"]

        # 4. Split POs (clusters of 3-5 txns just below $10,000)
        split_rows = []
        dept = random.choice(self.DEPARTMENTS)
        base_date = self._base_date + timedelta(days=50)
        for grp in range(5):
            n_in_group = random.randint(3, 5)
            for k in range(n_in_group):
                split_amount = round(random.uniform(8500, 9999), 2)
                split_rows.append(
                    {
                        "transaction_id": f"TXN_SPLIT_{grp}_{k}",
                        "invoice_number": f"INV_SPLIT_{grp}_{k}",
                        "po_number": f"PO_SPLIT_{grp}",
                        "gr_number": f"GR_SPLIT_{grp}_{k}",
                        "vendor_id": random.choice(vendors_df["vendor_id"].tolist()),
                        "vendor_name": f"SplitVendor{grp}",
                        "department": dept,
                        "category": "Office Supplies",
                        "amount": split_amount,
                        "po_amount": split_amount,
                        "gr_amount": split_amount,
                        "invoice_amount": split_amount,
                        "unit_price": round(split_amount / 10, 2),
                        "quantity": 10.0,
                        "invoice_quantity": 10.0,
                        "gr_quantity": 10.0,
                        "transaction_date": base_date + timedelta(days=grp * 7, hours=k),
                        "po_date": base_date + timedelta(days=grp * 7 - 1),
                        "delivery_date": base_date + timedelta(days=grp * 7 + 5),
                        "payment_date": base_date + timedelta(days=grp * 7 + 30),
                        "is_fraud": True,
                        "fraud_type": "split_po",
                        "fraud_flags": ["split_po"],
                        "vendor_age_days": 365,
                        "is_new_vendor": False,
                    }
                )
        df = pd.concat([df, pd.DataFrame(split_rows)], ignore_index=True)

        # 5. Quantity shortfall (15 transactions: invoice_qty > gr_qty by 20–40%)
        shortfall_idxs = df[~df["is_fraud"]].sample(15, random_state=5).index.tolist()
        for idx in shortfall_idxs:
            overcharge_pct = random.uniform(1.20, 1.40)
            orig_qty = df.at[idx, "quantity"]
            df.at[idx, "invoice_quantity"] = round(orig_qty * overcharge_pct, 2)
            df.at[idx, "gr_quantity"] = orig_qty
            df.at[idx, "invoice_amount"] = round(df.at[idx, "unit_price"] * df.at[idx, "invoice_quantity"], 2)
            df.at[idx, "is_fraud"] = True
            df.at[idx, "fraud_type"] = "quantity_shortfall"
            df.at[idx, "fraud_flags"] = df.at[idx, "fraud_flags"] + ["quantity_shortfall"]

        # 6. Fake shipments (12 transactions: no GR, future delivery)
        fake_idxs = df[~df["is_fraud"]].sample(12, random_state=6).index.tolist()
        for idx in fake_idxs:
            df.at[idx, "gr_number"] = None
            df.at[idx, "gr_amount"] = None
            df.at[idx, "gr_quantity"] = None
            df.at[idx, "delivery_date"] = datetime(2025, 6, 1) + timedelta(days=random.randint(0, 180))
            df.at[idx, "is_fraud"] = True
            df.at[idx, "fraud_type"] = "fake_shipment"
            df.at[idx, "fraud_flags"] = df.at[idx, "fraud_flags"] + ["fake_shipment"]

        # 7. Collusive rings are already embedded via shared bank/address in vendors
        ring_vids = vendors_df[vendors_df["cluster_id"].notna()]["vendor_id"].tolist()
        ring_txn_idxs = df[df["vendor_id"].isin(ring_vids) & ~df["is_fraud"]].index.tolist()
        for idx in ring_txn_idxs[:20]:
            df.at[idx, "is_fraud"] = True
            df.at[idx, "fraud_type"] = df.at[idx, "fraud_type"] or "collusive_ring"
            flags = df.at[idx, "fraud_flags"]
            if "collusive_ring" not in flags:
                df.at[idx, "fraud_flags"] = flags + ["collusive_ring"]

        df = df.reset_index(drop=True)
        return df
