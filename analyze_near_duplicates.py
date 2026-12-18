
import pandas as pd
from pathlib import Path

df = pd.read_csv("near_duplicate_results.csv")

# Extract class names safely from Windows paths
df["validation_class"] = df["validation_image"].apply(
    lambda x: Path(x).parent.name
)

df["training_class"] = df["training_image"].apply(
    lambda x: Path(x).parent.name
)

df["same_class"] = (
    df["validation_class"] == df["training_class"]
)

print("\n========== DISTANCE DISTRIBUTION ==========")
print(df["hash_distance"].value_counts().sort_index())

print("\n========== CLASS COMPARISON ==========")
print(df["same_class"].value_counts())

print("\n========== MOST COMMON CLASS PAIRS ==========")
print(
    df.groupby(
        ["validation_class", "training_class"]
    ).size().sort_values(ascending=False).head(20)
)

print("\n========== FIRST 30 MATCHES ==========")

print(
    df[
        [
            "hash_distance",
            "validation_class",
            "training_class",
            "validation_image",
            "training_image"
        ]
    ].head(30).to_string(index=False)
)

print("\n========== SUMMARY ==========")
print("Total potential pairs:", len(df))
print(
    "Exact perceptual hash matches:",
    (df["hash_distance"] == 0).sum()
)
print("Same-class matches:", df["same_class"].sum())
print("Different-class matches:", (~df["same_class"]).sum())
print(
    "Unique validation images:",
    df["validation_image"].nunique()
)

# Save detailed analysis
df.to_csv("near_duplicate_analysis.csv", index=False)

print("\nSaved: near_duplicate_analysis.csv")
