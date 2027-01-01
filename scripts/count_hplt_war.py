"""Count the websites in the HPLT 2.0 cleaned Waray data and their san/han use."""

import csv
import io
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

import requests
import zstandard

URL = "https://data.hplt-project.org/two/cleaned/war_Latn/1.jsonl.zst"
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
SOURCE_FILE = DATA_DIR / "hplt_war_Latn.jsonl.zst"
REPORT_FILE = DATA_DIR / "hplt_war_sites.csv"

S_WORDS = {"san", "sin"}
H_WORDS = {"han", "hin"}


def download():
    if SOURCE_FILE.exists():
        print(f"Using the downloaded file: {SOURCE_FILE}")
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    partial = SOURCE_FILE.with_suffix(".part")
    print("Downloading (about 36 MB)...")
    with requests.get(URL, stream=True, timeout=60) as response:
        response.raise_for_status()
        with open(partial, "wb") as file:
            for chunk in response.iter_content(chunk_size=1 << 20):
                file.write(chunk)
    partial.rename(SOURCE_FILE)


def read_documents():
    with open(SOURCE_FILE, "rb") as file:
        reader = zstandard.ZstdDecompressor().stream_reader(file, read_across_frames=True)
        for line in io.TextIOWrapper(reader, encoding="utf-8"):
            yield json.loads(line)


def sampled_sites():
    """Websites already seen in the FineWeb-2 samples."""
    sites = set()
    for path in DATA_DIR.glob("web_*.csv"):
        with open(path, encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                sites.add(urlparse(row["title"]).netloc.removeprefix("www."))
    return sites


def main():
    download()
    sites = defaultdict(lambda: {"documents": 0, "words": 0, "s": 0, "h": 0, "example": "", "url": ""})
    for document in read_documents():
        url = document["u"]
        site = urlparse(url).netloc.removeprefix("www.")
        words = re.findall(r"[^\W\d_]+", document["text"].lower())
        entry = sites[site]
        entry["documents"] += 1
        entry["words"] += len(words)
        entry["s"] += sum(word in S_WORDS for word in words)
        entry["h"] += sum(word in H_WORDS for word in words)
        if not entry["example"]:
            entry["url"] = url
            entry["example"] = " ".join(document["text"].split())[:200]

    seen = sampled_sites()
    rows = []
    for site, entry in sites.items():
        total = entry["s"] + entry["h"]
        rows.append({
            "site": site,
            "documents": entry["documents"],
            "words": entry["words"],
            "san_sin": entry["s"],
            "han_hin": entry["h"],
            "san_sin_share": round(entry["s"] / total, 2) if total else "",
            "in_fineweb_samples": "yes" if site in seen else "no",
            "example_url": entry["url"],
            "example_text": entry["example"],
            "use": "",
            "notes": "",
        })
    if not rows:
        print("No documents were read. Delete the downloaded file and run again.")
        return
    rows.sort(key=lambda row: row["words"], reverse=True)
    with open(REPORT_FILE, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    other = [row for row in rows if not row["site"].endswith("wikipedia.org")]
    # "Possibly S-Waray": mostly san/sin, with enough uses to mean something.
    s_sites = [row for row in other if row["san_sin"] >= 20 and row["san_sin_share"] >= 0.6]
    print(f"Documents: {sum(row['documents'] for row in rows)}")
    print(f"Websites (without Wikipedia): {len(other)}")
    print(f"  with 3 or more documents: {sum(row['documents'] >= 3 for row in other)}")
    print(f"  not in your FineWeb-2 samples: {sum(row['in_fineweb_samples'] == 'no' for row in other)}")
    print(f"  possibly S-Waray: {len(s_sites)}")
    print(f"Report saved to {REPORT_FILE}")


if __name__ == "__main__":
    main()