"""Write a few sentences from each candidate Waray website in HPLT for checking."""

import csv
import random
from collections import defaultdict
from urllib.parse import urlparse

from clean_web import clean_sentence, is_usable, split_sentences
from count_hplt_war import DATA_DIR, read_documents

SENTENCES_PER_SITE = 5
SEED = 42

CANDIDATE_SITES = """
medjugorje.org isumat.com bomboradyo.com archives.pia.gov.ph borongandiocese.org
tacloban.gov.ph catbalogan.gov.ph iamd1.wordpress.com rmn.ph news.pia.gov.ph
ueliserio.work unicode.org sagupasb.wordpress.com theprwcblogs.blogspot.com
pamughaton.wordpress.com warayblogger.com northernsamar.gov.ph
zamboangajournal.blogspot.com zamboangajournal.blogspot.co.il
sanroque-nsamar.gov.ph calbayogjournal.com leytesamardailynews.com
""".split()


def main():
    documents = defaultdict(list)
    for document in read_documents():
        site = urlparse(document["u"]).netloc.removeprefix("www.")
        if site in CANDIDATE_SITES:
            documents[site].append(document)

    random.seed(SEED)
    rows, seen = [], set()
    for site in CANDIDATE_SITES:
        pool = documents[site]
        random.shuffle(pool)
        per_document = []
        for document in pool:
            sentences = [clean_sentence(raw) for raw in split_sentences(document["text"])]
            sentences = [s for s in sentences if is_usable(s)]
            random.shuffle(sentences)
            per_document.append((document["u"], sentences))
            if len(per_document) == 50:
                break
        # Take one sentence from each document in turn, so one page cannot dominate.
        taken = 0
        for turn in range(SENTENCES_PER_SITE):
            for url, sentences in per_document:
                if taken < SENTENCES_PER_SITE and turn < len(sentences) and sentences[turn].lower() not in seen:
                    seen.add(sentences[turn].lower())
                    rows.append({"site": site, "url": url, "text": sentences[turn], "ok": "", "variety": "", "notes": ""})
                    taken += 1
        print(f"{site}: {taken}")

    path = DATA_DIR / "hplt_war_check.csv"
    if path.exists():
        print(f"{path} already exists. Rename it first so your marks are not overwritten.")
        return
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["site", "url", "text", "ok", "variety", "notes"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} sentences saved to {path}")


if __name__ == "__main__":
    main()