"""Type a sentence and see which language the prototype predicts."""

from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "baseline.joblib"
UNSURE_BELOW = 0.6


def main():
    if not MODEL_PATH.exists():
        raise SystemExit("No model found. Run train_baseline.py first.")
    model = joblib.load(MODEL_PATH)
    print("Type a sentence and press Enter. Press Enter on an empty line to quit.")
    while text := input("> ").strip():
        scores = sorted(zip(model.classes_, model.predict_proba([text])[0]),
                        key=lambda pair: pair[1], reverse=True)
        print("  " + "   ".join(f"{label}: {score:.0%}" for label, score in scores))
        if scores[0][1] < UNSURE_BELOW:
            print("  (unsure: try a longer sentence)")


if __name__ == "__main__":
    main()