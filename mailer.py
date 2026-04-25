import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pandas as pd
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "data", "analyzed_reviews.csv")

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

# ---------------------------------------------------------------------------
# Environment loading
# ---------------------------------------------------------------------------

def load_env() -> tuple[str, str, str]:
    """Load and validate email credentials from .env file."""
    load_dotenv(os.path.join(SCRIPT_DIR, ".env"))

    sender = os.getenv("SENDER_EMAIL", "").strip()
    password = os.getenv("SENDER_PASSWORD", "").strip()
    receiver = os.getenv("RECEIVER_EMAIL", "").strip()

    missing = [k for k, v in [
        ("SENDER_EMAIL", sender),
        ("SENDER_PASSWORD", password),
        ("RECEIVER_EMAIL", receiver),
    ] if not v]

    if missing:
        raise EnvironmentError(
            f"Missing required .env variables: {', '.join(missing)}"
        )

    return sender, password, receiver


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_data() -> pd.DataFrame:
    """Load analyzed reviews CSV and parse timestamps."""
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(
            f"analyzed_reviews.csv not found at {DATA_PATH}\n"
            "Run scraper.py then analyzer.py first."
        )

    df = pd.read_csv(DATA_PATH)

    if df.empty:
        raise ValueError("analyzed_reviews.csv is empty — nothing to report.")

    df["at"] = pd.to_datetime(df["at"], errors="coerce")
    return df


# ---------------------------------------------------------------------------
# HTML email builder
# ---------------------------------------------------------------------------

def build_html_email(df: pd.DataFrame) -> tuple[str, str]:
    """
    Build the HTML email body and subject line.
    Returns (subject, html_body).
    """
    # -- Date range ----------------------------------------------------------
    min_date = df["at"].min()
    max_date = df["at"].max()
    date_range = (
        f"{min_date.strftime('%b %d')} - {max_date.strftime('%b %d, %Y')}"
        if pd.notna(min_date) and pd.notna(max_date)
        else "Last 7 Days"
    )
    generated_at = datetime.now().strftime("%d %b %Y, %I:%M %p")

    subject = f"Blinkit Weekly App Review Report -- {date_range}"

    # -- Summary stats -------------------------------------------------------
    total = len(df)
    avg_rating = df["score"].mean()
    pct_negative = (df["sentiment"] == "Negative").sum() / total * 100

    # -- Category breakdown --------------------------------------------------
    cat_summary = (
        df.groupby("category")
        .agg(count=("score", "count"), avg_rating=("score", "mean"))
        .reset_index()
        .sort_values("count", ascending=False)
    )

    cat_rows_html = ""
    for _, row in cat_summary.iterrows():
        cat_rows_html += f"""
        <tr>
            <td style="padding:10px 16px; border-bottom:1px solid #eef0f5;">{row['category']}</td>
            <td style="padding:10px 16px; border-bottom:1px solid #eef0f5; text-align:center;">{int(row['count'])}</td>
            <td style="padding:10px 16px; border-bottom:1px solid #eef0f5; text-align:center;">{row['avg_rating']:.2f}</td>
        </tr>"""

    # -- Top 3 negative reviews ----------------------------------------------
    negative_df = (
        df[df["sentiment"] == "Negative"]
        .sort_values(["score", "thumbsUpCount"], ascending=[True, False])
        .head(3)
    )

    neg_cards_html = ""
    for _, row in negative_df.iterrows():
        review_date = (
            row["at"].strftime("%d %b %Y") if pd.notna(row["at"]) else "N/A"
        )
        content = str(row.get("content", "")).strip() or "No content provided."
        if len(content) > 280:
            content = content[:277] + "..."

        neg_cards_html += f"""
        <div style="background:#fff8f8; border-left:4px solid #ef4444; border-radius:6px;
                    padding:14px 18px; margin-bottom:14px;">
            <p style="margin:0 0 8px 0; color:#1a1a2e; font-size:14px; line-height:1.5;">
                &ldquo;{content}&rdquo;
            </p>
            <p style="margin:0; color:#888; font-size:12px;">
                Rating: {int(row['score'])}/5 &nbsp;&bull;&nbsp; {row.get('category', 'N/A')}
                &nbsp;&bull;&nbsp; {int(row.get('thumbsUpCount', 0))} helpful votes
                &nbsp;&bull;&nbsp; {review_date}
                &nbsp;&bull;&nbsp; <em>{row.get('userName', 'Anonymous')}</em>
            </p>
        </div>"""

    if not neg_cards_html:
        neg_cards_html = (
            '<p style="color:#555; font-style:italic;">No negative reviews found this week.</p>'
        )

    # -- Assemble full HTML --------------------------------------------------
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{subject}</title>
</head>
<body style="margin:0; padding:0; background:#f4f6fb;
             font-family:'Segoe UI', Arial, sans-serif; color:#1a1a2e;">

  <table width="100%" cellpadding="0" cellspacing="0"
         style="background:#f4f6fb; padding:32px 0;">
    <tr><td align="center">
      <table width="620" cellpadding="0" cellspacing="0"
             style="background:#ffffff; border-radius:14px;
                    box-shadow:0 4px 24px rgba(0,0,0,0.08);">

        <!-- Header banner -->
        <tr>
          <td style="background:linear-gradient(135deg,#1fba27 0%,#15932e 100%);
                     padding:32px 40px; text-align:center; border-radius:14px 14px 0 0;">
            <p style="margin:0 0 4px 0; color:rgba(255,255,255,0.75);
                      font-size:12px; letter-spacing:0.1em; text-transform:uppercase;">
              Weekly Digest
            </p>
            <h1 style="margin:0; color:#ffffff; font-size:22px; font-weight:700;">
              Blinkit App Review Report
            </h1>
            <p style="margin:8px 0 0 0; color:rgba(255,255,255,0.85); font-size:14px;">
              {date_range}
            </p>
          </td>
        </tr>

        <!-- Summary stat cards -->
        <tr>
          <td style="padding:32px 40px 8px 40px;">
            <h2 style="margin:0 0 18px 0; color:#1a1a2e; font-size:16px; font-weight:600;
                       border-bottom:2px solid #f0f2f8; padding-bottom:10px;">
              Summary
            </h2>
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td align="center" width="33%">
                  <div style="background:#f0f9f0; border-radius:10px; padding:16px 10px;">
                    <p style="margin:0; color:#15932e; font-size:26px; font-weight:700;">
                      {total:,}
                    </p>
                    <p style="margin:4px 0 0 0; color:#555; font-size:12px;">Total Reviews</p>
                  </div>
                </td>
                <td width="16"></td>
                <td align="center" width="33%">
                  <div style="background:#fffbf0; border-radius:10px; padding:16px 10px;">
                    <p style="margin:0; color:#d97706; font-size:26px; font-weight:700;">
                      {avg_rating:.2f} / 5
                    </p>
                    <p style="margin:4px 0 0 0; color:#555; font-size:12px;">Avg Rating</p>
                  </div>
                </td>
                <td width="16"></td>
                <td align="center" width="33%">
                  <div style="background:#fff4f4; border-radius:10px; padding:16px 10px;">
                    <p style="margin:0; color:#ef4444; font-size:26px; font-weight:700;">
                      {pct_negative:.1f}%
                    </p>
                    <p style="margin:4px 0 0 0; color:#555; font-size:12px;">Negative Reviews</p>
                  </div>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Category breakdown -->
        <tr>
          <td style="padding:28px 40px 8px 40px;">
            <h2 style="margin:0 0 14px 0; color:#1a1a2e; font-size:16px; font-weight:600;
                       border-bottom:2px solid #f0f2f8; padding-bottom:10px;">
              Category Breakdown
            </h2>
            <table width="100%" cellpadding="0" cellspacing="0"
                   style="border:1px solid #eef0f5; border-radius:8px;
                          border-collapse:collapse; overflow:hidden;">
              <thead>
                <tr style="background:#f7f8fc;">
                  <th style="padding:10px 16px; text-align:left; font-size:12px; color:#888;
                             text-transform:uppercase; letter-spacing:0.05em;
                             border-bottom:1px solid #eef0f5;">Category</th>
                  <th style="padding:10px 16px; text-align:center; font-size:12px; color:#888;
                             text-transform:uppercase; letter-spacing:0.05em;
                             border-bottom:1px solid #eef0f5;">Count</th>
                  <th style="padding:10px 16px; text-align:center; font-size:12px; color:#888;
                             text-transform:uppercase; letter-spacing:0.05em;
                             border-bottom:1px solid #eef0f5;">Avg Rating</th>
                </tr>
              </thead>
              <tbody>
                {cat_rows_html}
              </tbody>
            </table>
          </td>
        </tr>

        <!-- Top 3 negative reviews -->
        <tr>
          <td style="padding:28px 40px 8px 40px;">
            <h2 style="margin:0 0 14px 0; color:#1a1a2e; font-size:16px; font-weight:600;
                       border-bottom:2px solid #f0f2f8; padding-bottom:10px;">
              Top 3 Most Negative Reviews
            </h2>
            {neg_cards_html}
          </td>
        </tr>

        <!-- Footer -->
        <tr>
          <td style="background:#f7f8fc; padding:20px 40px; text-align:center;
                     border-top:1px solid #eef0f5; border-radius:0 0 14px 14px;">
            <p style="margin:0; color:#aaa; font-size:12px;">
              Generated by <strong>Blinkit App Review Bot</strong> &bull; {generated_at}
            </p>
            <p style="margin:4px 0 0 0; color:#ccc; font-size:11px;">
              Data sourced from Google Play Store &bull; Powered by Gemini 1.5 Flash
            </p>
          </td>
        </tr>

      </table>
    </td></tr>
  </table>

</body>
</html>"""

    return subject, html


# ---------------------------------------------------------------------------
# Email sender
# ---------------------------------------------------------------------------

def send_email(sender: str, password: str, receiver: str,
               subject: str, html_body: str) -> None:
    """Build MIME message and send via Gmail SMTP with STARTTLS."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = receiver
    msg.attach(MIMEText(html_body, "html"))

    print(f"Connecting to {SMTP_HOST}:{SMTP_PORT} ...")
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender, password)
        server.sendmail(sender, receiver, msg.as_string())

    print(f"Email sent successfully to {receiver}")


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def run_mailer() -> None:
    # 1. Load credentials
    try:
        sender, password, receiver = load_env()
    except EnvironmentError as e:
        print(f"Configuration error: {e}")
        return

    # 2. Load data
    try:
        df = load_data()
    except (FileNotFoundError, ValueError) as e:
        print(f"Data error: {e}")
        return

    print(f"Loaded {len(df)} reviews. Building email...")

    # 3. Build HTML
    subject, html_body = build_html_email(df)
    print(f"Subject: {subject}")

    # 4. Send
    try:
        send_email(sender, password, receiver, subject, html_body)
    except smtplib.SMTPAuthenticationError:
        print(
            "SMTP authentication failed.\n"
            "For Gmail, use an App Password — not your account password.\n"
            "Generate one at: https://myaccount.google.com/apppasswords"
        )
    except smtplib.SMTPException as e:
        print(f"SMTP error: {e}")
    except OSError as e:
        print(f"Network error (check internet connection): {e}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    run_mailer()
