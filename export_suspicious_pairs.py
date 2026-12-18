
import pandas as pd

df = pd.read_csv("near_duplicate_analysis.csv")

# Export exact perceptual-hash matches
exact = df[df["hash_distance"] == 0]

# Export pairs belonging to different classes
different = df[df["same_class"] == False]

# Combine both groups without duplicate rows
suspicious = pd.concat(
    [exact, different]
).drop_duplicates()

suspicious = suspicious.sort_values(
    by="hash_distance"
)

suspicious.to_csv(
    "suspicious_duplicate_pairs.csv",
    index=False
)

print("Exact hash matches:", len(exact))
print("Different-class pairs:", len(different))
print("Combined suspicious pairs:", len(suspicious))

print("\nFirst 30 suspicious pairs:")

print(
    suspicious[
        [
            "hash_distance",
            "validation_class",
            "training_class",
            "validation_image",
            "training_image"
        ]
    ].head(30).to_string(index=False)
)

print("\nSaved: suspicious_duplicate_pairs.csv")
