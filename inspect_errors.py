
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
ERROR_FILE = BASE_DIR / "model_analysis" / "incorrect_predictions.csv"

if not ERROR_FILE.exists():
    raise FileNotFoundError(f"File not found: {ERROR_FILE}")

df = pd.read_csv(ERROR_FILE)

print("=" * 70)
print("MOST COMMON DISEASE CONFUSIONS")
print("=" * 70)

# Find actual-to-predicted class pairs that occur most often.
pairs = (
    df.groupby(["actual_class", "predicted_class"])
    .size()
    .reset_index(name="error_count")
    .sort_values("error_count", ascending=False)
)

print("\nTOP 20 CONFUSED CLASS PAIRS:")
print(pairs.head(20).to_string(index=False))

# Find the most frequent incorrect predictions.
print("\nTOP 15 PREDICTED CLASSES AMONG ERRORS:")
print(
    df["predicted_class"]
    .value_counts()
    .head(15)
    .to_string()
)

# Save results for further analysis.
output_dir = BASE_DIR / "model_analysis"

pairs.to_csv(
    output_dir / "confused_class_pairs.csv",
    index=False
)

print("\nSaved: model_analysis/confused_class_pairs.csv")
