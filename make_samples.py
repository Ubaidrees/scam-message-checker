"""Sample messages ko rules checker se chala kar sample_results.csv banata hai."""
import pandas as pd

from checker import rules_check


def load_samples(path="sample_messages.txt"):
    blocks, expected, current = [], [], None
    for block in open(path, encoding="utf-8").read().split("---"):
        lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
        if not lines:
            continue
        label = None
        if lines[0].startswith("# expected:"):
            label = lines[0].split(":", 1)[1].strip()
            lines = lines[1:]
        blocks.append(" ".join(lines))
        expected.append(label)
    return blocks, expected


if __name__ == "__main__":
    messages, expected = load_samples()
    rows = []
    for msg, exp in zip(messages, expected):
        result = rules_check(msg)
        got = "SCAM" if result["verdict"] == "SCAM" else (
            "SUSPICIOUS" if "SUSPICIOUS" in result["verdict"] else "SAFE")
        rows.append({
            "Message": msg[:80] + ("..." if len(msg) > 80 else ""),
            "Expected": exp,
            "Verdict": result["verdict"],
            "Score": result["score"],
            "Reasons": " | ".join(result["reasons"]),
            "Match": "Yes" if got == exp else "No",
        })
    df = pd.DataFrame(rows)
    df.to_csv("sample_results.csv", index=False)
    print(df[["Expected", "Verdict", "Score", "Match"]].to_string(index=False))
    print("Accuracy:", (df["Match"] == "Yes").mean())
