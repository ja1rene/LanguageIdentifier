"""Sample FineWeb-2 again, this time with cleaning rules and a cap per website."""

import re
import sys
from collections import Counter
from urllib.parse import urlparse

from inspect_wikipedia import save_rows

LANGUAGES = ["ceb", "war"]
SENTENCES_PER_LANGUAGE = 200
MAX_PER_DOCUMENT = 2
MAX_PER_SITE = 10
MAX_DOCUMENTS = 20000
MIN_WORDS, MAX_WORDS = 4, 60

ABBREVIATIONS = r"(?:\b[A-Z]|\b(?:Sta|Sto|St|Dr|Atty|Engr|Gov|Gen|Maj|Sen|Rep|Pres|Insp|Brgy|Dept|Mr|Mrs|Jr|Sr|Hon|Jan|Feb))\.$"
SPAM = re.compile(r"£|\bbonus\b|\bcasino\b|\broulette\b|\bDVD\b", re.IGNORECASE)


def split_sentences(text):
    """Split text into sentences without breaking at initials and abbreviations."""
    sentences = []
    for line in text.split("\n"):
        buffer = ""
        for part in re.split(r"(?<=[.!?])\s+", line.strip()):
            buffer = f"{buffer} {part}".strip()
            if not re.search(ABBREVIATIONS, buffer):
                sentences.append(buffer)
                buffer = ""
        if buffer:
            sentences.append(buffer)
    return sentences


def clean_sentence(sentence):
    """Strip verse numbers, datelines and headline labels."""
    sentence = re.sub(r"^[\s¶|*\-]+", "", sentence)
    sentence = re.sub(r"^[\d_:]+(?:[a-z]+(?=[A-Z]))?\s*", "", sentence)
    sentence = re.sub(r"^(?:Cebuano|Waray(?:-Waray)?) [Nn]ews:\s*", "", sentence)
    sentence = re.sub(r"^[A-Z][A-Za-z ]*(?:CITY|City)?(?:, Philippines)?\s*(?:\([^)]*\))?\s*(?:–|--| - )\s*", "", sentence)
    return sentence.strip(" |")


def is_usable(sentence):
    words = sentence.split()
    if not MIN_WORDS <= len(words) <= MAX_WORDS:
        return False
    if not re.search(r"[.!?][\"'”’)]*$", sentence) or SPAM.search(sentence):
        return False
    if re.search(ABBREVIATIONS, sentence):
        return False
    return sum(c.isalpha() or c.isspace() for c in sentence) / len(sentence) >= 0.8


def collect(language):
    from sample_web import SEED, SOURCES
    from datasets import load_dataset

    repo, config = SOURCES[language]
    stream = load_dataset(repo, name=config, split="train", streaming=True)
    stream = stream.shuffle(seed=SEED, buffer_size=1000)
    rows, seen, per_site = [], set(), Counter()
    for document in stream.take(MAX_DOCUMENTS):
        url = document.get("url", "")
        site = urlparse(url).netloc.removeprefix("www.")
        if site.endswith("wikipedia.org"):
            continue
        taken = 0
        for raw in split_sentences(document["text"]):
            if taken == MAX_PER_DOCUMENT or per_site[site] == MAX_PER_SITE:
                break
            sentence = clean_sentence(raw)
            if is_usable(sentence) and sentence.lower() not in seen:
                seen.add(sentence.lower())
                rows.append({"language": language, "title": url, "text": sentence})
                taken += 1
                per_site[site] += 1
        if len(rows) >= SENTENCES_PER_LANGUAGE:
            break
    return rows[:SENTENCES_PER_LANGUAGE]


def main():
    for language in sys.argv[1:] or LANGUAGES:
        try:
            rows = collect(language)
        except Exception as error:
            print(f"[{language}] download failed: {error}")
            continue
        path = save_rows(f"web_clean_{language}.csv", rows)
        sites = Counter(urlparse(row["title"]).netloc for row in rows)
        print(f"[{language}] {len(rows)} sentences from {len(sites)} websites saved to {path}")


if __name__ == "__main__":
    main()