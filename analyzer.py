import os
import time
import json
import re
import pandas as pd
from groq import Groq
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_CSV = os.path.join(SCRIPT_DIR, "data", "reviews.csv")
OUTPUT_CSV = os.path.join(SCRIPT_DIR, "data", "analyzed_reviews.csv")

VALID_CATEGORIES = {
    "App Issue",
    "Delivery Delay",
    "Stock Issue",
    "Pricing",
    "Customer Support",
    "Positive Feedback",
    "Other",
}
VALID_SENTIMENTS = {"Positive", "Negative", "Neutral"}

MAX_RETRIES = 3
DELAY_BETWEEN_REVIEWS = 0.5
PROGRESS_INTERVAL = 10

# ---------------------------------------------------------------------------
# Groq setup
# ---------------------------------------------------------------------------

def init_groq() -> Groq:
    load_dotenv(os.path.join(SCRIPT_DIR, ".env"))
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY not found in .env file.")
    return Groq(api_key=api_key)


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

PROMPT_TEMPLATE = """You are a review analyst for a grocery delivery app.

Analyze the following customer review and respond ONLY with a valid JSON object — no explanation, no markdown, no extra text.

JSON format:
{{"category": "<category>", "sentiment": "<sentiment>"}}

Allowed categories: App Issue, Delivery Delay, Stock Issue, Pricing, Customer Support, Positive Feedback, Other
Allowed sentiments: Positive, Negative, Neutral

Review:
\"\"\"{review}\"\"\"
"""


# ---------------------------------------------------------------------------
# Classify
# ---------------------------------------------------------------------------

def classify_review(client: Groq, review_text: str) -> dict:
    prompt = PROMPT_TEMPLATE.format(review=review_text.strip())

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
            )
            raw = response.choices[0].message.content.strip()
            raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
            raw = re.sub(r"\s*```$", "", raw)

            parsed = json.loads(raw)
            category = parsed.get("category", "Other")
            sentiment = parsed.get("sentiment", "Neutral")

            if category not in VALID_CATEGORIES:
                category = "Other"
            if sentiment not in VALID_SENTIMENTS:
                sentiment = "Neutral"

            return {"category": category, "sentiment": sentiment}

        except (json.JSONDecodeError, ValueError) as e:
            print(f"  [Attempt {attempt}/{MAX_RETRIES}] JSON parse error: {e}")
        except Exception as e:
            print(f"  [Attempt {attempt}/{MAX_RETRIES}] API error: {str(e)[:120]}")

        if attempt < MAX_RETRIES:
            time.sleep(2 ** attempt)

    print("  All retries failed. Using fallback values.")
    return {"category": "Other", "sentiment": "Neutral"}


# ---------------------------------------------------------------------------
# Quality filter
# ---------------------------------------------------------------------------

def filter_quality(df: pd.DataFrame) -> pd.DataFrame:
    df['content'] = df['content'].astype(str).str.strip()

    # Remove less than 10 characters
    df = df[df['content'].str.len() >= 10]

    # Remove emoji-only reviews
    emoji_pattern = re.compile(
        r'^[\U0001F000-\U0001FFFF\u2600-\u26FF\u2700-\u27BF\s]+$',
        flags=re.UNICODE
    )
    df = df[~df['content'].apply(lambda x: bool(emoji_pattern.match(x)))]

    # Remove single/double word reviews
    df = df[df['content'].apply(lambda x: len(x.split()) >= 3)]

    # Remove reviews with no alphabetic characters
    df = df[df['content'].apply(lambda x: bool(re.search('[a-zA-Z]', x)))]

    df = df.reset_index(drop=True)
    return df

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def analyze_reviews():
    if not os.path.exists(INPUT_CSV):
        print(f"ERROR: Input file not found at {INPUT_CSV}")
        print("Please run scraper.py first.")
        return

    df = pd.read_csv(INPUT_CSV)
    total = len(df)

    if total == 0:
        print("reviews.csv is empty. Nothing to analyze.")
        return

    print(f"Loaded {total} reviews from {INPUT_CSV}")

    # Apply quality filters
    df = filter_quality(df)
    print(f"After quality filter: {len(df)} reviews remaining.")

    # Cap at 500
    df = df.head(500)
    total = len(df)
    print(f"Processing {total} reviews...\n")

    try:
        client = init_groq()
    except EnvironmentError as e:
        print(f"ERROR: {e}")
        return

    print("Groq client initialized (llama-3.3-70b-versatile). Starting analysis...\n")

    categories = []
    sentiments = []

    for idx, row in df.iterrows():
        review_text = str(row.get("content", "")).strip()

        if not review_text:
            categories.append("Other")
            sentiments.append("Neutral")
        else:
            result = classify_review(client, review_text)
            categories.append(result["category"])
            sentiments.append(result["sentiment"])

        review_num = idx + 1
        if review_num % PROGRESS_INTERVAL == 0 or review_num == total:
            print(f"  Progress: {review_num}/{total} reviews analyzed...")

        if review_num < total:
            time.sleep(DELAY_BETWEEN_REVIEWS)

    df["category"] = categories
    df["sentiment"] = sentiments

    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False)

    print(f"\nAnalysis complete!")
    print(f"  Total reviews analyzed : {total}")
    print(f"  Output saved to        : {OUTPUT_CSV}")

    print("\nCategory breakdown:")
    print(df["category"].value_counts().to_string())
    print("\nSentiment breakdown:")
    print(df["sentiment"].value_counts().to_string())


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    analyze_reviews()