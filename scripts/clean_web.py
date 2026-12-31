"""Sample FineWeb-2 with cleaning rules (version 3), only from websites not reviewed before."""

import csv
import re
import sys
from collections import Counter
from urllib.parse import urlparse

from inspect_wikipedia import OUTPUT_DIR, save_rows

LANGUAGES = ["ceb", "war"]
SENTENCES_PER_LANGUAGE = 200
MAX_PER_DOCUMENT = 2
MAX_PER_SITE = 10
MAX_DOCUMENTS = 60000
MIN_WORDS, MAX_WORDS = 4, 60

ABBREVIATIONS = r"(?:\b[A-Z]|\b(?:Sta|Sto|St|Dr|Atty|Engr|Gov|Gen|Maj|Sen|Rep|Pres|Insp|Brgy|Dept|Mr|Mrs|Jr|Sr|Hon|Jan|Feb|Elem|No))\.$"
SPAM = re.compile(r"£|\bbonus\b|\bcasino\b|\broulette\b|\bDVD\b", re.IGNORECASE)

# Dictionary pages and machine-translated pages found during manual review.
BLOCKED_SITES = {"cebu.sandayong.com", "wsgames.ru", "datemypet.com", "coinfalls.com",
                 "magnezyum.info", "cuyopress.com",
                 "bangsamoro.gov.ph"}  # Tausug pages tagged as Waray
# A dateline such as "TAGBILARAN CITY, Abril 11 (PIA)-" or "June 24 (PIA)-".
PIA_DATELINE = r"^[^.!?]{0,40}(?:\.\s*\d{1,2})?\s*\(PIA\)\s*(?:–|—|--|-)\s*"
# A headline stuck to the next word, such as "MindanaoDAVAO".
GLUED_TEXT = re.compile(r"[a-z][A-Z]{3,}")
DOUBLED_WORD = re.compile(r"\b(sa|ang|an|nga)\s+\1\b", re.IGNORECASE)
MAX_CAPITALISED_SHARE = 0.6

# Common short words. One list serves Cebuano and Waray: this check only removes
# other languages, it does not decide between the two.
VISAYAN_WORDS = set("""
ang an sa ha han hin san sin nan nga ug ngan mga si ni hi kan kang kay dili diri
wala waray pa na ra la man gyud gud jud lang usa kini ini mao amo akong akon imong
imo iyang iya among amon atong aton kamo kita sila hira siya niya ako ko ka mo nako
nimo naton unsa ano asa hain kon kun kung apan pero aron para usab liwat ba basin
ngari didi adi niini hini hiton iton ani niadtong hadton karon yana dinhi didto
""".split())
ENGLISH_WORDS = set("""
the of and to is are was were this that these you your i for with it we our my be
been have has had on not they their or what how will would can could from by as if
there which who when just but so do does did about
""".split())
# Words that are common in Tagalog but not in Cebuano or Waray.
TAGALOG_WORDS = {"ng", "hindi", "yung", "ito", "naman"}


def looks_visayan(sentence):
    """Return True if Visayan common words are present and outnumber English ones."""
    words = re.findall(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*", sentence.lower())
    visayan = sum(word in VISAYAN_WORDS for word in words)
    english = sum(word in ENGLISH_WORDS for word in words)
    tagalog = sum(word in TAGALOG_WORDS for word in words)
    return visayan > english and tagalog < 2


def site_of(url):
    return urlparse(url).netloc.removeprefix("www.")


def reviewed_sites():
    """Return the websites that appear in earlier web samples."""
    sites = set()
    for path in OUTPUT_DIR.glob("web_*.csv"):
        with open(path, encoding="utf-8-sig", newline="") as file:
            sites.update(site_of(row["title"]) for row in csv.DictReader(file))
    return sites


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
    sentence = re.sub(PIA_DATELINE, "", sentence)
    return sentence.strip(" |")


def is_usable(sentence):
    words = sentence.split()
    if not MIN_WORDS <= len(words) <= MAX_WORDS:
        return False
    if not re.search(r"[.!?][\"'”’)]*$", sentence) or SPAM.search(sentence):
        return False
    if re.search(ABBREVIATIONS, sentence):
        return False
    if not looks_visayan(sentence):
        return False
    if GLUED_TEXT.search(sentence) or DOUBLED_WORD.search(sentence):
        return False
    # Lists of names and titles are mostly capitalised words.
    if sum(word[0].isupper() for word in words) / len(words) > MAX_CAPITALISED_SHARE:
        return False
    return sum(c.isalpha() or c.isspace() for c in sentence) / len(sentence) >= 0.8


def collect(language):
    from sample_web import SEED, SOURCES
    from datasets import load_dataset

    repo, config = SOURCES[language]
    stream = load_dataset(repo, name=config, split="train", streaming=True)
    stream = stream.shuffle(seed=SEED, buffer_size=1000)
    rows, seen, per_site = [], set(), Counter()
    skip = BLOCKED_SITES | reviewed_sites()
    for document in stream.take(MAX_DOCUMENTS):
        url = document.get("url", "")
        site = site_of(url)
        if site in skip or site.endswith("wikipedia.org"):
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
        path = save_rows(f"web_test_{language}.csv", rows)
        sites = Counter(urlparse(row["title"]).netloc for row in rows)
        print(f"[{language}] {len(rows)} sentences from {len(sites)} websites saved to {path}")


if __name__ == "__main__":
    main()