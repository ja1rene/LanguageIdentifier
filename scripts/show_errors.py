"""Save every validation sentence the prototype got wrong, so you can read them."""

import csv
from collections import Counter

import joblib

from train_baseline import MODEL_PATH, ROOT


def main():
    with open(ROOT / "data" / "processed" / "validation.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    model = joblib.load(MODEL_PATH)
    predicted = model.predict([row["text"] for row in rows])

    wrong = [{"true": row["language"], "predicted": guess, "site": row["site"], "text": row["text"]}
             for row, guess in zip(rows, predicted) if row["language"] != guess]
    wrong.sort(key=lambda row: (row["true"], row["predicted"]))
    path = ROOT / "data" / "processed" / "errors.csv"
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["true", "predicted", "site", "text"])
        writer.writeheader()
        writer.writerows(wrong)
    for (true, guess), count in Counter((r["true"], r["predicted"]) for r in wrong).most_common():
        print(f"{true} predicted as {guess}: {count}")
    print(f"{len(wrong)} wrong sentences saved to {path}")


if __name__ == "__main__":
    main()