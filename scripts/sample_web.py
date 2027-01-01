"""Sample web sentences from FineWeb-2 (ceb, war, tl) and FineWeb (en)."""

import sys

from datasets import load_dataset

from inspect_wikipedia import save_rows, split_sentences, summarise

SOURCES = {
    "ceb": ("HuggingFaceFW/fineweb-2", "ceb_Latn"),
    "war": ("HuggingFaceFW/fineweb-2", "war_Latn"),
    "tl": ("HuggingFaceFW/fineweb-2", "fil_Latn"),
    "en": ("HuggingFaceFW/fineweb", "default"),
}
SENTENCES_PER_LANGUAGE = 200
MAX_PER_DOCUMENT = 2
MAX_DOCUMENTS = 2000
SEED = 42


def collect(language):
    repo, config = SOURCES[language]
    stream = load_dataset(repo, name=config, split="train", streaming=True)
    stream = stream.shuffle(seed=SEED, buffer_size=1000)
    rows, seen = [], set()
    for document in stream.take(MAX_DOCUMENTS):
        for sentence in split_sentences(document["text"])[:MAX_PER_DOCUMENT]:
            if sentence not in seen:
                seen.add(sentence)
                rows.append({"language": language, "title": document.get("url", ""), "text": sentence})
        if len(rows) >= SENTENCES_PER_LANGUAGE:
            break
    return rows[:SENTENCES_PER_LANGUAGE]


def main():
    for language in sys.argv[1:] or SOURCES:
        if language not in SOURCES:
            print(f"Unknown language '{language}'. Choose from: {', '.join(SOURCES)}")
            continue
        try:
            rows = collect(language)
        except Exception as error:
            print(f"[{language}] download failed: {error}")
            continue
        if not rows:
            print(f"[{language}] no sentences found")
            continue
        path = save_rows(f"web_sample_{language}.csv", rows)
        share, _ = summarise(rows)
        print(f"[{language}] {len(rows)} sentences saved to {path}")
        print(f"[{language}] share with a repeated pattern: {share:.0%}")


if __name__ == "__main__":
    main()