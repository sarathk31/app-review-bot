import os
import re
from datetime import datetime, timedelta, timezone
import pandas as pd
from google_play_scraper import Sort, reviews

# ---------------------------------------------------------------------------
# PII Scrubbing
# ---------------------------------------------------------------------------

PII_PATTERNS = [
    (r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', '[REDACTED_EMAIL]'),
    (r'\b[6-9]\d{9}\b', '[REDACTED_PHONE]'),
    (r'\b\d{12}\b', '[REDACTED_AADHAAR]'),
]

def scrub_pii(text: str) -> str:
    if not text:
        return text
    for pattern, replacement in PII_PATTERNS:
        text = re.sub(pattern, replacement, text)
    return text

# ---------------------------------------------------------------------------
# Scraper
# ---------------------------------------------------------------------------

def scrape_reviews():
    package_name = 'com.grofers.customerapp'
    print(f"Starting review scraping for {package_name}...")

    end_date = datetime.now(timezone.utc).replace(tzinfo=None)
    start_date = end_date - timedelta(days=7)

    print(f"Date range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")

    try:
        all_reviews = []
        continuation_token = None
        batch_size = 200

        while True:
            result, continuation_token = reviews(
                package_name,
                lang='en',
                country='in',
                sort=Sort.NEWEST,
                count=batch_size,
                continuation_token=continuation_token
            )

            if not result:
                break

            oldest_in_batch = result[-1]['at']
            all_reviews.extend(result)

            if oldest_in_batch < start_date:
                break

            if not continuation_token:
                break

        filtered_reviews = []
        for r in all_reviews:
            if r['at'] >= start_date:
                filtered_reviews.append({
                    'reviewId': r['reviewId'],
                    'userName': r['userName'],
                    'score': r['score'],
                    'content': scrub_pii(str(r['content'])),
                    'at': r['at'],
                    'thumbsUpCount': r['thumbsUpCount']
                })

        if not filtered_reviews:
            print("No reviews found in the last 7 days.")
            return

        pii_count = sum(
            1 for rev in filtered_reviews
            if '[REDACTED' in rev['content']
        )
        print(f"Successfully fetched {len(filtered_reviews)} reviews from the last 7 days.")
        print(f"PII scrubbed in {pii_count} reviews.")

        df = pd.DataFrame(filtered_reviews)

        script_dir = os.path.dirname(os.path.abspath(__file__))
        data_dir = os.path.join(script_dir, 'data')
        os.makedirs(data_dir, exist_ok=True)

        csv_path = os.path.join(data_dir, 'reviews.csv')
        df.to_csv(csv_path, index=False)
        print(f"Reviews saved to {csv_path}")

    except Exception as e:
        print(f"An error occurred while scraping reviews: {e}")

if __name__ == "__main__":
    scrape_reviews()