
import pandas as pd
from pathlib import Path

file_path = Path(
    "plantvillage_analysis/incorrect_predictions.csv"
)

df = pd.read_csv(file_path)

print("\n========== ERROR DISTRIBUTION ==========")

actual_errors = (
    df.groupby("Actual Class")
    .size()
    .sort_values(ascending=False)
)

print("\nErrors by actual disease:")
print(actual_errors.to_string())

print("\n========== CONFIDENCE ANALYSIS ==========")

df["Confidence Group"] = pd.cut(
    df["Confidence (%)"],
    bins=[0, 50, 70, 85, 100],
    labels=[
        "Below 50%",
        "50-70%",
        "70-85%",
        "85-100%"
    ],
    include_lowest=True
)

print("\nIncorrect predictions by confidence:")
print(df["Confidence Group"].value_counts().sort_index())

print("\n========== MOST CONFIDENT WRONG PREDICTIONS ==========")

print(
    df.sort_values(
        "Confidence (%)",
        ascending=False
    )[
        [
            "Actual Class",
            "Predicted Class",
            "Confidence (%)"
        ]
    ].head(15).to_string(index=False)
)

print("\n========== SUMMARY ==========")

print("Total incorrect:", len(df))
print(
    "Average incorrect prediction confidence:",
    round(df["Confidence (%)"].mean(), 2),
    "%"
)

print("\nAnalysis completed!")
