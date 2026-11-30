import sys
from pathlib import Path
from datetime import datetime
import streamlit as st

# Ensure project root and streamlit_app are in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
for p in [str(BASE_DIR), str(APP_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import data_service
except ImportError:
    from streamlit_app import data_service

try:
    from views.dashboard import show as show_dashboard
    from views.transactions import show as show_transactions
    from views.fraud_detection import show as show_fraud
    from views.graph_analytics import show as show_graph
    from views.investigation import show as show_investigation
    from views.analytics import show as show_analytics
    from views.upload import show as show_upload
except ImportError:
    from streamlit_app.views.dashboard import show as show_dashboard
    from streamlit_app.views.transactions import show as show_transactions
    from streamlit_app.views.fraud_detection import show as show_fraud
    from streamlit_app.views.graph_analytics import show as show_graph
    from streamlit_app.views.investigation import show as show_investigation
    from streamlit_app.views.analytics import show as show_analytics
    from streamlit_app.views.upload import show as show_upload

st.set_page_config(
    page_title="TraceGuard — Supply Chain Fraud Detection",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ══════════════════════════════════════════════════════════════════════════════
# COLOR PALETTE (RIARY DESIGN: Black, Mahogany, Molten Lava, Cyprus, Dusty Teal)
# Primary Accent: #00D4C4 / #007A7A (Dusty Teal)
# Critical Danger: #FF3333 / #7A0000 (Molten Lava)
# Threat Container: #3D0000 (Rich Mahogany)
# Surface / Card: #0C1A1E / #004040 (Deep Cyprus)
# Background: #05080A (Pure Deep Obsidian)
# Text: #FFFFFF, #7FEFE3, #8FA8B0
# ══════════════════════════════════════════════════════════════════════════════

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=IBM+Plex+Sans:wght@400;500;600;700&family=Fira+Code:wght@400;500;600&display=swap');

/* HIDE DEFAULT STREAMLIT MULTIPAGE LIST */
[data-testid="stSidebarNav"] {
    display: none !important;
}

/* Base typography applied safely without breaking icon fonts */
html, body, .stMarkdown, p, label, input, button {
    font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #E2ECEF;
}

h1, h2, h3, .brand-title {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    letter-spacing: -0.4px;
}

code, pre, .fira {
    font-family: 'Fira Code', monospace !important;
}

/* Backgrounds - Deep Obsidian & Rich Cyprus Tint */
.stApp {
    background: radial-gradient(circle at 15% 15%, #0B191D 0%, #05080A 85%) !important;
    color: #E2ECEF !important;
}

section[data-testid="stSidebar"] {
    background-color: #070D10 !important;
    border-right: 1px solid #142C33 !important;
}
section[data-testid="stSidebar"] > div {
    background-color: #070D10 !important;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
    max-width: 98% !important;
}

/* Navigation Menu - Glowing Dusty Teal Accent */
div[data-testid="stRadio"] > label { display: none; }
div[data-testid="stRadio"] > div { flex-direction: column; gap: 4px; }
div[data-testid="stRadio"] > div > label {
    background: transparent !important;
    border: none !important;
    border-radius: 6px !important;
    padding: 10px 14px !important;
    color: #8FA8B0 !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    cursor: pointer !important;
    transition: all 0.2s ease !important;
    width: 100% !important;
}
div[data-testid="stRadio"] > div > label:hover {
    background: rgba(0, 212, 196, 0.08) !important;
    color: #FFFFFF !important;
}
div[data-testid="stRadio"] > div [aria-checked="true"] {
    background: linear-gradient(90deg, rgba(0, 122, 122, 0.35) 0%, rgba(0, 64, 64, 0.15) 100%) !important;
    color: #00E5D4 !important;
    border-left: 3px solid #00D4C4 !important;
    font-weight: 700 !important;
    box-shadow: inset 0 0 12px rgba(0, 212, 196, 0.05);
}

/* Metric Cards - Deep Cyprus Surface with Distinctive Accent Borders */
.metric-card {
    background: #0B181D;
    border: 1px solid #16363E;
    border-left: 3.5px solid #00D4C4;
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 8px;
    height: 100%;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
    transition: transform 0.2s ease, border-color 0.2s ease;
}
.metric-card:hover {
    border-color: #007A7A;
    transform: translateY(-2px);
}
.metric-card.danger {
    border-left-color: #FF3333;
    background: linear-gradient(135deg, #1A0505 0%, #0B181D 70%);
}
.metric-card.warning {
    border-left-color: #FFB703;
    background: linear-gradient(135deg, #1C1202 0%, #0B181D 70%);
}
.metric-card.success {
    border-left-color: #00D4C4;
    background: linear-gradient(135deg, #021C18 0%, #0B181D 70%);
}
.metric-card.violet {
    border-left-color: #9D4EDD;
    background: linear-gradient(135deg, #160424 0%, #0B181D 70%);
}

.metric-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.9px;
    text-transform: uppercase;
    color: #7AA2AC;
    margin-bottom: 6px;
}
.metric-value {
    font-size: 27px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.5px;
    line-height: 1.1;
}
.metric-sub {
    font-size: 11px;
    color: #7AA2AC;
    margin-top: 6px;
}
.metric-trend-up { color: #00E5D4; font-weight: 700; }
.metric-trend-down { color: #FF4D4D; font-weight: 700; }

/* Risk Badges - Molten Lava, Cyprus & Teal */
.badge-critical {
    background: rgba(255, 51, 51, 0.18);
    color: #FF5555;
    border: 1px solid rgba(255, 51, 51, 0.45);
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.5px;
    display: inline-block;
}
.badge-high {
    background: rgba(255, 183, 3, 0.18);
    color: #FFB703;
    border: 1px solid rgba(255, 183, 3, 0.45);
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 700;
    display: inline-block;
}
.badge-medium {
    background: rgba(0, 212, 196, 0.16);
    color: #00E5D4;
    border: 1px solid rgba(0, 212, 196, 0.4);
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 700;
    display: inline-block;
}
.badge-low {
    background: rgba(34, 197, 94, 0.16);
    color: #34D399;
    border: 1px solid rgba(34, 197, 94, 0.4);
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 700;
    display: inline-block;
}

/* Section Header with Teal Glow */
.section-header {
    font-size: 12.5px;
    font-weight: 700;
    letter-spacing: 0.7px;
    text-transform: uppercase;
    color: #7FEFE3;
    border-bottom: 1px solid #16363E;
    padding-bottom: 8px;
    margin-bottom: 14px;
}

/* Info card in Cyprus style */
.info-card {
    background: #0B181D;
    border: 1px solid #16363E;
    border-radius: 8px;
    padding: 16px 18px;
    margin-bottom: 12px;
}

/* Status dots */
.status-dot-green { display: inline-block; width: 8px; height: 8px; background: #00E5D4; border-radius: 50%; margin-right: 6px; box-shadow: 0 0 6px #00E5D4; }
.status-dot-blue { display: inline-block; width: 8px; height: 8px; background: #007A7A; border-radius: 50%; margin-right: 6px; }

/* Table styling */
.stDataFrame {
    border: 1px solid #16363E !important;
    border-radius: 8px !important;
}

/* Input elements - Deep Cyprus */
.stSelectbox > div > div, .stTextInput > div > div {
    background: #0B181D !important;
    border-color: #16363E !important;
    color: #FFFFFF !important;
    border-radius: 6px !important;
}
.stSelectbox > div > div:focus-within, .stTextInput > div > div:focus-within {
    border-color: #00D4C4 !important;
    box-shadow: 0 0 0 1px #00D4C4 !important;
}

/* Buttons - Dusty Teal Primary / Cyprus Secondary */
.stButton > button {
    background: #0E242B !important;
    border: 1px solid #18444E !important;
    color: #7FEFE3 !important;
    border-radius: 6px !important;
    font-size: 13px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    background: #143A45 !important;
    border-color: #00D4C4 !important;
    color: #FFFFFF !important;
    box-shadow: 0 0 12px rgba(0, 212, 196, 0.2) !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #00A89C 0%, #007A7A 100%) !important;
    border: 1px solid #00D4C4 !important;
    color: #FFFFFF !important;
    font-weight: 700 !important;
    box-shadow: 0 2px 10px rgba(0, 122, 122, 0.4) !important;
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #00C4B4 0%, #008F8F 100%) !important;
    box-shadow: 0 0 16px rgba(0, 212, 196, 0.5) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { background: transparent; border-bottom: 1px solid #16363E; gap: 8px; }
.stTabs [data-baseweb="tab"] { background: transparent; color: #7AA2AC; border: none; border-bottom: 2px solid transparent; padding: 8px 16px; font-size: 13px; font-weight: 600; }
.stTabs [aria-selected="true"] { background: transparent !important; color: #00E5D4 !important; border-bottom: 2.5px solid #00D4C4 !important; }

/* Alert */
.stAlert { border-radius: 8px !important; border-left: 4px solid !important; }
</style>
"""

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 12px 0 18px; border-bottom: 1px solid #16363E; margin-bottom: 14px;">
        <div style="display:flex; align-items:center; gap:10px;">
            <span style="font-size:26px;">🛡️</span>
            <div>
                <div class="brand-title" style="font-size:19px; font-weight:800; color:#FFFFFF; letter-spacing:-0.4px;">
                    TraceGuard
                </div>
                <div style="font-size:9.5px; color:#00D4C4; letter-spacing:1.2px; text-transform:uppercase; font-weight:700;">
                    Supply Chain Intelligence
                </div>
            </div>
        </div>
        <div style="margin-top:6px; font-size:10.5px; color:#678790;">
            Procure-to-Pay Audit Platform
        </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio("Navigation", [
        "🏠  Executive Dashboard",
        "📋  Transaction Monitor",
        "🔍  Fraud Detection Engine",
        "🕸️  Graph Analytics",
        "🕵️  Investigation Workspace",
        "📊  Analytics & Evaluation",
        "⬆️  Dataset Ingestion",
    ], label_visibility="collapsed")

    # Engine Status Indicator
    st.markdown("<div style='height:1px; background:#16363E; margin: 18px 0 12px;'></div>", unsafe_allow_html=True)
    if data_service.is_api_online():
        st.markdown("""
        <div style="display:flex;align-items:center;gap:6px;padding:0 4px;">
            <span class="status-dot-green"></span>
            <span style="font-size:11px;color:#00E5D4;font-weight:700;">FastAPI Connected (Port 8000)</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="display:flex;align-items:center;gap:6px;padding:0 4px;">
            <span class="status-dot-green"></span>
            <span style="font-size:11px;color:#00E5D4;font-weight:700;">AI Engine Active (In-Process)</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div style="margin-top:10px; padding: 0 4px;">
        <div style="font-size:10px; color:#678790; font-family:'Fira Code',monospace;">
            Version: 1.0.0 (Production)
        </div>
        <div style="font-size:10px; color:#678790; font-family:'Fira Code',monospace;">
            Palette: Cyprus · Molten · Dusty Teal
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── Dynamic Page Routing ──────────────────────────────────────────────────────
if "Dashboard" in page:
    show_dashboard()
elif "Transaction" in page:
    show_transactions()
elif "Fraud" in page:
    show_fraud()
elif "Graph" in page:
    show_graph()
elif "Investigation" in page:
    show_investigation()
elif "Analytics" in page:
    show_analytics()
elif "Dataset" in page or "Upload" in page:
    show_upload()
else:
    show_dashboard()
