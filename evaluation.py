"""Evaluate the offline LangGraph workflow on a labelled local dataset.

This is a small, self-made evaluation set. It checks that the workflow behaves
as designed; it is not a claim about accuracy on all real-world fraud.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

# Evaluation must be reproducible offline, even if a developer key exists.
os.environ.pop("GROQ_API_KEY", None)

from graph import check_message_with_graph  # noqa: E402

DATA_PATH = Path(__file__).parent / "data" / "evaluation_messages.csv"
OUTPUT_PATH = Path(__file__).parent / "data" / "evaluation_results.csv"


def main() -> None:
    frame = pd.read_csv(DATA_PATH)
    rows = []
    for _, row in frame.iterrows():
        result = check_message_with_graph(str(row["message"]))
        rows.append({
            "message": row["message"],
            "expected_verdict": row["expected_verdict"],
            "predicted_verdict": result["verdict"],
            "score": result["score"],
            "confidence": result["confidence"],
            "scam_type": result["scam_type"],
            "correct": result["verdict"] == row["expected_verdict"],
        })
    output = pd.DataFrame(rows)
    output.to_csv(OUTPUT_PATH, index=False)
    accuracy = output["correct"].mean() * 100
    print(f"Cases: {len(output)}")
    print(f"Correct: {int(output['correct'].sum())}")
    print(f"Accuracy on local labelled set: {accuracy:.1f}%")
    print(output.groupby("expected_verdict")["correct"].agg(["sum", "count", "mean"]))
    wrong = output[~output["correct"]]
    if not wrong.empty:
        print("\nWrong cases:")
        print(wrong[["message", "expected_verdict", "predicted_verdict", "score"]].to_string(index=False))


if __name__ == "__main__":
    main()
