from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
MODEL_DIR = DATA_DIR / "models"

for d in [RAW_DIR, PROCESSED_DIR, MODEL_DIR]:
    d.mkdir(parents=True, exist_ok=True)

DB_URL = f"sqlite:///{BASE_DIR}/traceguard.db"
API_HOST = "0.0.0.0"
API_PORT = 8000
STREAMLIT_PORT = 8501

FRAUD_TYPES = [
    "duplicate_invoice", "price_inflation", "ghost_vendor",
    "split_po", "quantity_shortfall", "fake_shipment", "collusive_ring"
]

RISK_THRESHOLDS = {"LOW": 30, "MEDIUM": 60, "HIGH": 80, "CRITICAL": 100}

CATEGORY_PRICE_BENCHMARKS = {
    "Electronics": (500, 5000),
    "Office Supplies": (10, 500),
    "Machinery": (5000, 50000),
    "Raw Materials": (100, 10000),
    "Services": (1000, 25000),
    "Logistics": (500, 8000),
    "Chemicals": (200, 5000),
    "Furniture": (200, 3000),
}

SPLIT_PO_THRESHOLD = 10000.0  # Approval threshold
BENFORD_EXPECTED = {
    1: 0.301, 2: 0.176, 3: 0.125, 4: 0.097, 5: 0.079,
    6: 0.067, 7: 0.058, 8: 0.051, 9: 0.046
}
