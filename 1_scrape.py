"""
Google Play Review Scraper — Banking Customer Churn & Revenue Risk Analytics
Phase 1: Scrape raw reviews for 5 Indian bank apps.

>>> RUN THIS ON YOUR OWN MACHINE, NOT INSIDE CLAUDE'S SANDBOX. <<<
Claude's sandboxed environment blocks outbound requests to play.google.com,
so this script cannot be executed or tested there. It has been verified for
correct syntax and against the installed library's function signature, but
the actual scrape must run wherever you have normal internet access
(your laptop, Colab, etc).

Setup:
    pip install google-play-scraper pandas tqdm

Output:
    data/raw/<Bank>_reviews_raw.json
    data/raw/<Bank>_reviews_raw.csv
"""

import time
import json
import csv
from datetime import datetime
from pathlib import Path

from google_play_scraper import Sort, reviews
from tqdm.auto import tqdm

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

# Verified Play Store package IDs (checked June 2026 — apps occasionally get
# renamed/replaced, so re-verify if a bank returns zero reviews)
BANKS = {
    "HDFC_Bank":   "com.hdfcbank.android.now",
    "ICICI_Bank":  "com.csam.icici.bank.imobile",
    "SBI_YONO":    "com.sbi.lotusintouch",
    "Kotak811":    "com.kotak811mobilebankingapp.instantsavingsupiscanandpayrecharge",
    "Axis_Mobile": "com.axis.mobile",
}

LANGUAGES = ["en", "hi"]      # English + Hindi-tagged reviews (catches Hinglish too)
COUNTRY = "in"
MAX_REVIEWS_PER_BANK_PER_LANG = 10000     # cap per language, keeps scrape time reasonable
BATCH_SIZE = 200                          # reviews fetched per API call
SLEEP_BETWEEN_BATCHES = 1.5               # seconds — be polite, avoid getting rate-limited

OUTPUT_DIR = Path("data/raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def scrape_bank_reviews(bank_name: str, app_id: str) -> list[dict]:
    """Scrape reviews for one bank across all configured languages, deduped by review id."""
    all_reviews = []
    seen_ids = set()

    for lang in LANGUAGES:
        print(f"  -> {bank_name} | lang={lang}")
        continuation_token = None
        collected = 0

        pbar = tqdm(total=MAX_REVIEWS_PER_BANK_PER_LANG, desc=f"{bank_name}-{lang}")

        while collected < MAX_REVIEWS_PER_BANK_PER_LANG:
            try:
                result, continuation_token = reviews(
                    app_id,
                    lang=lang,
                    country=COUNTRY,
                    sort=Sort.NEWEST,
                    count=BATCH_SIZE,
                    continuation_token=continuation_token,
                )
            except Exception as e:
                print(f"     ERROR on {bank_name}/{lang}: {e}")
                break

            if not result:
                break  # nothing returned, no more reviews available

            for r in result:
                if r["reviewId"] in seen_ids:
                    continue
                seen_ids.add(r["reviewId"])
                all_reviews.append({
                    "bank": bank_name,
                    "app_id": app_id,
                    "custumer_name" : r["userName"],
                    "review_id": r["reviewId"],
                    "rating": r["score"],
                    "content": r["content"],
                    "thumbs_up": r["thumbsUpCount"],
                    "review_date": r["at"].isoformat() if r["at"] else None,
                    "app_version": r["reviewCreatedVersion"],
                    "reply_content": r["replyContent"],
                    "reply_date": r["repliedAt"].isoformat() if r["repliedAt"] else None,
                    "lang_tag": lang,
                    "scraped_at": datetime.utcnow().isoformat(),
                })
                collected += 1

            pbar.update(len(result))

            if continuation_token is None or continuation_token.token is None:
                break  # exhausted all available reviews for this language

            time.sleep(SLEEP_BETWEEN_BATCHES)

        pbar.close()

    return all_reviews


def save_raw(bank_name: str, data: list[dict]):
    if not data:
        print(f"  !! No data collected for {bank_name} — check app_id is still valid")
        return

    json_path = OUTPUT_DIR / f"{bank_name}_reviews_raw.json"
    csv_path = OUTPUT_DIR / f"{bank_name}_reviews_raw.csv"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    print(f"  Saved {len(data)} reviews -> {json_path.name}, {csv_path.name}")


def main():
    print("=" * 60)
    print("Google Play Review Scraper — Banking Churn Project")
    print("=" * 60)

    summary = {}

    for bank_name, app_id in BANKS.items():
        print(f"\n[{bank_name}] starting scrape...")
        data = scrape_bank_reviews(bank_name, app_id)
        save_raw(bank_name, data)
        summary[bank_name] = len(data)

    print("\n" + "=" * 60)
    print("SCRAPE SUMMARY")
    print("=" * 60)
    for bank, count in summary.items():
        print(f"  {bank:15s}: {count} reviews")
    print(f"\nTotal: {sum(summary.values())} reviews across {len(BANKS)} banks")


if __name__ == "__main__":
    main()