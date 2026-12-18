
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ANALYSIS_DIR = BASE_DIR / "pest_analysis"

# Load per-class results
df = pd.read_csv(
    ANALYSIS_DIR / "per_class_metrics.csv"
)

# Lowest recall classes
print("\n========== 15 WEAKEST PEST CLASSES ==========")

weakest = df.sort_values(
    "recall",
    ascending=True
).head(15)

print(
    weakest[
        ["pest_name", "correct", "total", "recall"]
    ].to_string(index=False)
)

# Highest recall classes
print("\n========== 10 BEST PEST CLASSES ==========")

best = df.sort_values(
    "recall",
    ascending=False
).head(10)

print(
    best[
        ["pest_name", "correct", "total", "recall"]
    ].to_string(index=False)
)

# Most common incorrect predictions
errors = pd.read_csv(
    ANALYSIS_DIR / "incorrect_predictions.csv"
)

print("\n========== TOP CONFUSION PAIRS ==========")

pairs = (
    errors.groupby(
        ["actual_pest", "predicted_pest"]
    )
    .size()
    .reset_index(name="count")
    .sort_values("count", ascending=False)
    .head(20)
)

print(pairs.to_string(index=False))

# Save analysis
weakest.to_csv(
    ANALYSIS_DIR / "weakest_classes.csv",
    index=False
)

pairs.to_csv(
    ANALYSIS_DIR / "top_confusion_pairs.csv",
    index=False
)

print("\nAnalysis files saved successfully.")
