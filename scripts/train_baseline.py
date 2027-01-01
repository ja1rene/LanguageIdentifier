"""Train the character n-gram prototype, with and without short pieces of text."""

import csv
import random
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "baseline.joblib"
SEED = 42
PIECES_PER_SENTENCE = 3
MAX_PIECE_WORDS = 5


def load(name):
    with open(ROOT / "data" / "processed" / f"{name}.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    return [row["text"] for row in rows], [row["language"] for row in rows]


def cut(sentence, length, rng):
    """Take `length` neighbouring words, lower case and without end punctuation, like a chat."""
    words = sentence.split()
    start = rng.randrange(max(1, len(words) - length + 1))
    return " ".join(words[start:start + length]).strip(".,!?;:\"'“”()").lower()


def add_pieces(texts, labels):
    rng = random.Random(SEED)
    new_texts, new_labels = list(texts), list(labels)
    for text, label in zip(texts, labels):
        for _ in range(PIECES_PER_SENTENCE):
            piece = cut(text, rng.randint(1, MAX_PIECE_WORDS), rng)
            if piece:
                new_texts.append(piece)
                new_labels.append(label)
    return new_texts, new_labels


def train(texts, labels):
    model = Pipeline([
        ("features", TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2,
                                     sublinear_tf=True)),
        ("classifier", LogisticRegression(max_iter=2000, class_weight="balanced")),
    ])
    print(f"Training on {len(texts)} examples...")
    return model.fit(texts, labels)


def main():
    train_texts, train_labels = load("train")
    valid_texts, valid_labels = load("validation")

    models = {
        "sentences only": train(train_texts, train_labels),
        "with short pieces": train(*add_pieces(train_texts, train_labels)),
    }

    # The same validation sentences, cut to different lengths.
    print(f"\nMacro F1 by text length\n{'':<14}" + "".join(f"{name:>20}" for name in models))
    for length in [1, 2, 3, 5, None]:
        rng = random.Random(SEED)
        texts = [cut(t, length, rng) if length else t for t in valid_texts]
        scores = [f1_score(valid_labels, m.predict(texts), average="macro") for m in models.values()]
        name = f"{length} word(s)" if length else "full sentence"
        print(f"{name:<14}" + "".join(f"{score:>20.3f}" for score in scores))

    model = models["with short pieces"]
    predicted = model.predict(valid_texts)
    labels = list(model.classes_)
    print("\nFull sentences, model with short pieces")
    print(classification_report(valid_labels, predicted, digits=3))
    print("Confusion matrix (rows = true language, columns = predicted)")
    print("      " + "".join(f"{label:>6}" for label in labels))
    for label, counts in zip(labels, confusion_matrix(valid_labels, predicted, labels=labels)):
        print(f"{label:<6}" + "".join(f"{count:>6}" for count in counts))

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()