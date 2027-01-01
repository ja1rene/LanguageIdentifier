"""Build prototype training and validation sets for ceb, war, tl and en.

Each website goes entirely to training or entirely to validation.
"""

import csv
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

import clean_web as cw
from count_hplt_war import read_documents

SEED = 42
PER_LANGUAGE = 2000
PER_DOCUMENT = 2
PER_SITE = {"war": 150, "ceb": 20, "tl": 20, "en": 20}
MAX_DOCUMENTS = 40000
VALIDATION_SHARE = 0.2
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

WAR_SITES = set("""
medjugorje.org isumat.com bomboradyo.com archives.pia.gov.ph borongandiocese.org
tacloban.gov.ph catbalogan.gov.ph iamd1.wordpress.com rmn.ph news.pia.gov.ph
ueliserio.work sagupasb.wordpress.com theprwcblogs.blogspot.com northernsamar.gov.ph
zamboangajournal.blogspot.com sanroque-nsamar.gov.ph calbayogjournal.com warayblogger.com
""".split())
EXCLUDED = cw.BLOCKED_SITES | {"jw.org", "download.jw.org", "wol.jw.org", "tl.scribd.com"}


def site_of(url):
    site = cw.site_of(url)
    # The same blog is published under several country addresses.
    return re.sub(r"\.blogspot\.[a-z.]+$", ".blogspot.com", site)


def has_good_shape(sentence):
    """The checks from clean_web that do not depend on the language."""
    words = sentence.split()
    if not cw.MIN_WORDS <= len(words) <= cw.MAX_WORDS:
        return False
    if not re.search(r"[.!?][\"'”’)]*$", sentence) or cw.SPAM.search(sentence):
        return False
    if re.search(cw.ABBREVIATIONS, sentence) or cw.GLUED_TEXT.search(sentence):
        return False
    if sum(word[0].isupper() for word in words) / len(words) > cw.MAX_CAPITALISED_SHARE:
        return False
    return sum(c.isalpha() or c.isspace() for c in sentence) / len(sentence) >= 0.8


def looks_machine_translated(url):
    """Common address patterns of auto-translated Cebuano pages."""
    return urlparse(url).netloc.startswith("ceb.") or "/ceb/" in url or "lang=ceb" in url


def collect(language, documents, seen):
    rows, per_site = [], Counter()
    usable = cw.is_usable if language in ("ceb", "war") else has_good_shape
    for url, text in documents:
        site = site_of(url)
        if site in EXCLUDED or site.endswith("wikipedia.org"):
            continue
        if language == "ceb" and looks_machine_translated(url):
            continue
        taken = 0
        for raw in cw.split_sentences(text):
            if taken == PER_DOCUMENT or per_site[site] == PER_SITE[language]:
                break
            sentence = cw.clean_sentence(raw)
            if usable(sentence) and sentence.lower() not in seen:
                seen.add(sentence.lower())
                rows.append({"language": language, "site": site, "url": url, "text": sentence})
                taken += 1
                per_site[site] += 1
        if len(rows) >= PER_LANGUAGE:
            break
    return rows


def war_documents():
    documents = [(d["u"], d["text"]) for d in read_documents() if site_of(d["u"]) in WAR_SITES]
    random.Random(SEED).shuffle(documents)
    return documents


def web_documents(language):
    from datasets import load_dataset
    from sample_web import SOURCES

    repo, config = SOURCES[language]
    stream = load_dataset(repo, name=config, split="train", streaming=True)
    for document in stream.shuffle(seed=SEED, buffer_size=1000).take(MAX_DOCUMENTS):
        yield document.get("url", ""), document["text"]


def assign_sites(rows, side_of):
    """Send whole websites to validation until it holds about 20% of the rows."""
    counts = Counter(row["site"] for row in rows)
    wanted = len(rows) * VALIDATION_SHARE
    held = sum(n for site, n in counts.items() if side_of.get(site) == "validation")
    new_sites = sorted(site for site in counts if site not in side_of)
    random.Random(SEED).shuffle(new_sites)
    for site in new_sites:
        if held < wanted and held + counts[site] <= wanted * 1.3:
            side_of[site] = "validation"
            held += counts[site]
        else:
            side_of[site] = "train"


def main():
    seen, side_of, splits = set(), {}, defaultdict(list)
    for language in ["war", "ceb", "tl", "en"]:
        print(f"[{language}] collecting...")
        documents = war_documents() if language == "war" else web_documents(language)
        rows = collect(language, documents, seen)
        assign_sites(rows, side_of)
        for row in rows:
            splits[side_of[row["site"]]].append(row)
        sides = Counter(side_of[row["site"]] for row in rows)
        sites = len({row["site"] for row in rows})
        print(f"[{language}] {len(rows)} sentences from {sites} websites: "
              f"{sides['train']} train, {sides['validation']} validation")
        if min(sides["train"], sides["validation"]) < 50:
            raise SystemExit(f"Too little {language} data. Nothing was saved; send me this output.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        with open(OUTPUT_DIR / f"{name}.csv", "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["language", "site", "url", "text"])
            writer.writeheader()
            writer.writerows(rows)
    print(f"Saved train.csv and validation.csv to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()