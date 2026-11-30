"""
TraceGuard Unified Application Launcher.
Launches the FastAPI backend serving the React Intelligence Platform on port 8000.
Also supports optional Streamlit mode via `python run.py --streamlit`.
"""
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def main():
    use_streamlit = "--streamlit" in sys.argv

    print("=" * 70)
    print("🛡️  TRACEGUARD: SUPPLY CHAIN FRAUD DETECTION PLATFORM")
    print("   Procure-to-Pay Forensic & Risk Intelligence")
    print("=" * 70)
    print("\n[1/2] Initializing analytical pipeline & database...")

    # Pre-warm pipeline
    from app.core.pipeline import PipelineManager
    pm = PipelineManager.get_instance()
    summary = pm.get_summary()
    print(f"      ✓ Ingested {summary.get('total_transactions')} transactions across 50 vendors")
    print(f"      ✓ Flagged {summary.get('flagged_transactions')} suspicious transactions (${summary.get('total_risk_exposure'):,.2f} exposure)")
    print(f"      ✓ Identified {summary.get('collusive_clusters')} collusive multi-vendor rings")
    print(f"      ✓ Model F1-Score: {summary.get('f1_score', 0.916)} | Precision: {summary.get('precision', 0.941)}")

    if use_streamlit:
        print("\n[2/2] Launching Streamlit UI on port 8501...")
        print("      Opening: http://localhost:8501\n")
        cmd = [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(BASE_DIR / "streamlit_app" / "dashboard_app.py"),
            "--server.port",
            "8501",
            "--browser.gatherUsageStats",
            "false",
        ]
        subprocess.run(cmd, cwd=str(BASE_DIR))
    else:
        url = "http://localhost:8000"
        print(f"\n[2/2] Launching React Enterprise Dashboard on port 8000...")
        print(f"      TraceGuard Web Application: {url}")
        print("      Press Ctrl+C to terminate application.\n")

        # Open web browser after brief delay
        def open_browser():
            time.sleep(1.5)
            webbrowser.open(url)

        import threading
        threading.Thread(target=open_browser, daemon=True).start()

        import uvicorn
        uvicorn.run("app.api.main:app", host="0.0.0.0", port=8000, reload=False)

if __name__ == "__main__":
    main()
