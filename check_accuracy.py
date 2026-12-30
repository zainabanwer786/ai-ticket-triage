"""
Step 4 - Measure how accurate Claude's labels are, using the answer key.
No AI, no cost - runs entirely on your laptop.

Reads:   classified_tickets.csv  (Claude's labels, from step 3)
         answer_key_FAKE.csv     (the correct labels)
Writes:  accuracy_summary.txt    (the headline numbers - for your CV / interview)
         mismatches_to_review.csv (every ticket where Claude disagreed - review these by hand)

Usage:  python check_accuracy.py
"""
import pandas as pd

ai = pd.read_csv("classified_tickets.csv")
key = pd.read_csv("answer_key_FAKE.csv")
tickets = pd.read_csv("tickets_redacted.csv")

df = key.merge(ai, on="Ticket ID", how="left").merge(
    tickets[["Ticket ID", "Subject_redacted", "Description_redacted"]], on="Ticket ID", how="left")

# Duplicates are copies of other tickets - count each real ticket once
df = df[df["duplicate_of"].isna()].copy()

FIELDS = [("Category", "true_category", "ai_category"),
          ("Urgency", "true_urgency", "ai_urgency"),
          ("Sentiment", "true_sentiment", "ai_sentiment"),
          ("Team", "true_team", "ai_team")]

lines = [f"ACCURACY REPORT - {len(df)} unique tickets classified by Claude", "=" * 60]
for name, true_col, ai_col in FIELDS:
    df[f"{name}_correct"] = df[true_col] == df[ai_col]
    acc = df[f"{name}_correct"].mean()
    lines.append(f"{name:<10} {acc:6.1%}  ({df[f'{name}_correct'].sum()}/{len(df)} correct)")

# The most important error for a school-bus company: a HIGH (safety) ticket marked lower
missed_high = df[(df["true_urgency"] == "High") & (df["ai_urgency"] != "High")]
false_high = df[(df["true_urgency"] != "High") & (df["ai_urgency"] == "High")]
lines += ["", "SAFETY CHECK (urgency)",
          f"Truly High tickets:            {(df['true_urgency'] == 'High').sum()}",
          f"High tickets Claude MISSED:    {len(missed_high)}   <- most serious error type",
          f"Tickets wrongly raised to High: {len(false_high)}   <- less serious (extra caution)"]

lines += ["", "URGENCY - true (rows) vs Claude (columns)",
          pd.crosstab(df["true_urgency"], df["ai_urgency"]).to_string()]

lines += ["", "CATEGORY ACCURACY BY CATEGORY"]
by_cat = df.groupby("true_category")["Category_correct"].agg(["mean", "count"]).sort_values("mean")
for cat, r in by_cat.iterrows():
    lines.append(f"  {cat:<30} {r['mean']:6.1%}  (n={int(r['count'])})")

report = "\n".join(lines)
print(report)
with open("accuracy_summary.txt", "w", encoding="utf-8") as f:
    f.write(report)

# Every ticket with at least one wrong label -> review by hand
wrong = df[~df[[f"{n}_correct" for n, _, _ in FIELDS]].all(axis=1)]
cols = ["Ticket ID", "Subject_redacted", "Description_redacted"]
for name, true_col, ai_col in FIELDS:
    cols += [true_col, ai_col]
cols += ["ai_reason"]
wrong[cols].to_csv("mismatches_to_review.csv", index=False)
print(f"\n{len(wrong)} tickets with at least one disagreement -> mismatches_to_review.csv")
