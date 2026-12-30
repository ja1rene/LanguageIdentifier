"""Sample random Wikipedia sentences and measure how repetitive they are."""

import csv
import re
import sys
import time
from collections import Counter
from pathlib import Path

import requests

LANGUAGES = ["ceb", "war", "tl", "en"]
SENTENCES_PER_LANGUAGE = 200
MAX_PER_ARTICLE = 3
MAX_REQUESTS = 60
HEADERS = {"User-Agent": "VisayanLID-student-research/0.1 (data inspection)"}
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def fetch_random_intros(language, attempts=4):
    """Return the opening text of up to 20 random articles."""
    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(
                f"https://{language}.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "format": "json",
                    "generator": "random",
                    "grnnamespace": 0,
                    "grnlimit": 20,
                    "prop": "extracts",
                    "explaintext": 1,
                    "exintro": 1,
                    "exlimit": 20,
                },
                headers=HEADERS,
                timeout=60,
            )
            response.raise_for_status()
            break
        except requests.RequestException as error:
            if attempt == attempts:
                raise
            wait = 10 * attempt
            print(f"[{language}] request failed, retrying in {wait}s: {error}")
            time.sleep(wait)
    pages = response.json().get("query", {}).get("pages", {})
    return [(page["title"], page.get("extract", "")) for page in pages.values()]


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [part.strip() for part in parts if len(part.split()) >= 4]


def to_pattern(sentence):
    """Hide numbers and capitalised words so templated sentences look identical."""
    pattern = re.sub(r"\d+(?:[.,]\d+)*", "0", sentence)
    pattern = re.sub(r"\b[A-ZÑ][\w'-]*", "N", pattern)
    return re.sub(r"N(?:[ ,]+N)+", "N", pattern)


def collect(language):
    rows, seen = [], set()
    for _ in range(MAX_REQUESTS):
        for title, text in fetch_random_intros(language):
            for sentence in split_sentences(text)[:MAX_PER_ARTICLE]:
                if sentence not in seen:
                    seen.add(sentence)
                    rows.append({"language": language, "title": title, "text": sentence})
        if len(rows) >= SENTENCES_PER_LANGUAGE:
            break
        time.sleep(1)
    return rows[:SENTENCES_PER_LANGUAGE]


def summarise(rows):
    """Return the share of sentences whose pattern occurs more than once."""
    counts = Counter(to_pattern(row["text"]) for row in rows)
    repeated = sum(n for n in counts.values() if n > 1)
    share = repeated / len(rows) if rows else 0.0
    return share, counts.most_common(3)


def save_rows(filename, rows):
    """Write rows to data/raw without overwriting a file that may hold your marks."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    number = 2
    while path.exists():
        path = OUTPUT_DIR / f"{Path(filename).stem}_{number}.csv"
        number += 1
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=["language", "title", "text", "ok", "notes"])
        writer.writeheader()
        writer.writerows(rows)
    return path


def main():
    for language in sys.argv[1:] or LANGUAGES:
        try:
            rows = collect(language)
        except (requests.RequestException, ValueError) as error:
            print(f"[{language}] download failed: {error}")
            continue
        share, common = summarise(rows)
        path = save_rows(f"wiki_sample_{language}.csv", rows)
        print(f"\n[{language}] {len(rows)} sentences saved to {path}")
        print(f"[{language}] share with a repeated pattern: {share:.0%}")
        for pattern, count in common:
            if count > 1:
                print(f"   {count}x  {pattern[:90]}")


if __name__ == "__main__":
    main()