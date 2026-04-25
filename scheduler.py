import time
import schedule
from datetime import datetime

import scraper
import analyzer
import mailer

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def timestamp() -> str:
    """Return a formatted timestamp string for log lines."""
    return datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")


def log(msg: str) -> None:
    print(f"{timestamp()} {msg}", flush=True)


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run_pipeline() -> None:
    """
    Execute the full pipeline in order:
      1. scraper.scrape_reviews()
      2. analyzer.analyze_reviews()
      3. mailer.run_mailer()

    If any step raises an exception, the error is logged and the run is
    aborted — subsequent steps are skipped for that run.
    """
    log("=" * 55)
    log("Pipeline started.")
    log("=" * 55)

    # ── Step 1: Scrape ───────────────────────────────────────────────────
    log("Step 1/3 — Scraping reviews...")
    try:
        scraper.scrape_reviews()
        log("Step 1/3 — Scraping complete.")
    except Exception as e:
        log(f"Step 1/3 FAILED: {e}")
        log("Aborting pipeline run.")
        return

    # ── Step 2: Analyze ──────────────────────────────────────────────────
    log("Step 2/3 — Analyzing reviews with Gemini...")
    try:
        analyzer.analyze_reviews()
        log("Step 2/3 — Analysis complete.")
    except Exception as e:
        log(f"Step 2/3 FAILED: {e}")
        log("Aborting pipeline run.")
        return

    # ── Step 3: Send email ───────────────────────────────────────────────
    log("Step 3/3 — Sending email digest...")
    try:
        mailer.run_mailer()
        log("Step 3/3 — Email sent.")
    except Exception as e:
        log(f"Step 3/3 FAILED: {e}")
        return

    log("=" * 55)
    log("Pipeline completed successfully.")
    log("=" * 55)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    log("Scheduler started.")

    # Run once immediately on startup (for testing / first-run verification)
    log("Running pipeline immediately on startup...")
    run_pipeline()

    # Schedule every Sunday at 09:00
    schedule.every().sunday.at("09:00").do(run_pipeline)
    log("Scheduled: pipeline will run every Sunday at 09:00 AM.")
    log("Waiting for next scheduled run... (Ctrl+C to stop)\n")

    while True:
        schedule.run_pending()
        time.sleep(60)
