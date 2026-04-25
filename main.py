import argparse
import subprocess
import sys
import os
from datetime import datetime

import scraper
import analyzer
import mailer

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def timestamp() -> str:
    return datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")


def log(msg: str) -> None:
    print(f"{timestamp()} {msg}", flush=True)


def section(title: str) -> None:
    log("=" * 55)
    log(title)
    log("=" * 55)


# ---------------------------------------------------------------------------
# Individual step runners
# ---------------------------------------------------------------------------

def run_scrape() -> bool:
    """Run scraper. Returns True on success, False on failure."""
    log("Starting: Scrape reviews from Google Play Store...")
    try:
        scraper.scrape_reviews()
        log("Done: Scrape completed successfully.")
        return True
    except Exception as e:
        log(f"FAILED: Scraper raised an error — {e}")
        return False


def run_analyze() -> bool:
    """Run analyzer. Returns True on success, False on failure."""
    log("Starting: Analyze reviews with Gemini AI...")
    try:
        analyzer.analyze_reviews()
        log("Done: Analysis completed successfully.")
        return True
    except Exception as e:
        log(f"FAILED: Analyzer raised an error — {e}")
        return False


def run_mail() -> bool:
    """Run mailer. Returns True on success, False on failure."""
    log("Starting: Send weekly email digest...")
    try:
        mailer.run_mailer()
        log("Done: Email sent successfully.")
        return True
    except Exception as e:
        log(f"FAILED: Mailer raised an error — {e}")
        return False


def run_all() -> None:
    """Run all three steps in sequence. Abort on first failure."""
    section("Full Pipeline — Scrape → Analyze → Mail")

    log("Step 1/3 — Scrape")
    if not run_scrape():
        log("Aborting pipeline: scrape step failed.")
        sys.exit(1)

    log("Step 2/3 — Analyze")
    if not run_analyze():
        log("Aborting pipeline: analyze step failed.")
        sys.exit(1)

    log("Step 3/3 — Mail")
    if not run_mail():
        log("Pipeline finished with errors on the mail step.")
        sys.exit(1)

    section("Pipeline completed successfully.")


def run_dashboard() -> None:
    """Launch the Streamlit dashboard via subprocess."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dashboard_path = os.path.join(script_dir, "dashboard.py")

    if not os.path.exists(dashboard_path):
        log(f"FAILED: dashboard.py not found at {dashboard_path}")
        sys.exit(1)

    log("Launching Streamlit dashboard — opening in browser...")
    log("Press Ctrl+C to stop the server.")
    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", dashboard_path],
            check=True,
        )
    except KeyboardInterrupt:
        log("Dashboard server stopped by user.")
    except subprocess.CalledProcessError as e:
        log(f"FAILED: Streamlit exited with error code {e.returncode}")
        sys.exit(e.returncode)
    except FileNotFoundError:
        log("FAILED: Streamlit is not installed. Run: pip install streamlit")
        sys.exit(1)


# ---------------------------------------------------------------------------
# CLI setup
# ---------------------------------------------------------------------------

DESCRIPTION = """
Blinkit App Review Bot — CLI
==============================
Run any stage of the pipeline manually.

Commands:
  scrape      Fetch last 7 days of Blinkit reviews from Google Play
  analyze     Categorize & detect sentiment via Gemini AI
  mail        Send the weekly HTML email digest via Gmail SMTP
  all         Run scrape → analyze → mail in sequence
  dashboard   Launch the interactive Streamlit dashboard

Usage examples:
  python main.py scrape
  python main.py analyze
  python main.py mail
  python main.py all
  python main.py dashboard
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "command",
        choices=["scrape", "analyze", "mail", "all", "dashboard"],
        help="Pipeline step to execute.",
    )
    return parser


# ---------------------------------------------------------------------------
# Single-step command wrappers (used by dispatch)
# ---------------------------------------------------------------------------

def cmd_scrape() -> None:
    section("Scrape")
    if not run_scrape():
        sys.exit(1)


def cmd_analyze() -> None:
    section("Analyze")
    if not run_analyze():
        sys.exit(1)


def cmd_mail() -> None:
    section("Mail")
    if not run_mail():
        sys.exit(1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = build_parser()

    # Print full help when called with no arguments
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)

    args = parser.parse_args()

    dispatch = {
        "scrape":    cmd_scrape,
        "analyze":   cmd_analyze,
        "mail":      cmd_mail,
        "all":       run_all,
        "dashboard": run_dashboard,
    }

    dispatch[args.command]()
