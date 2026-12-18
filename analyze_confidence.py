
import pandas as pd
import numpy as np
from pathlib import Path

from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss
import matplotlib.pyplot as plt

# Load complete validation report
report_path = Path(
    "plantvillage_analysis/incorrect_predictions.csv"
)

errors = pd.read_csv(report_path)

# Load class-wise validation performance
class_report = pd.read_csv(
    "plantvillage_analysis/classification_report.csv",
    index_col=0
)

# Show high-confidence errors
high_confidence = errors[
    errors["Confidence (%)"] >= 85
].sort_values(
    "Confidence (%)",
    ascending=False
)

print("\nHIGH-CONFIDENCE INCORRECT PREDICTIONS")
print("Count:", len(high_confidence))

print(
    high_confidence[
        [
            "Actual Class",
            "Predicted Class",
            "Confidence (%)"
        ]
    ].head(20).to_string(index=False)
)

# Confidence distribution
print("\nCONFIDENCE SUMMARY")
print(errors["Confidence (%)"].describe())

# Per-class recall and F1
print("\nLOWEST RECALL CLASSES")

class_metrics = class_report.loc[
    ~class_report.index.isin(
        ["accuracy", "macro avg", "weighted avg"]
    )
]

class_metrics = class_metrics.sort_values("recall")

print(
    class_metrics[
        ["precision", "recall", "f1-score", "support"]
    ].head(10).to_string()
)

# Save a list of high-confidence errors
high_confidence.to_csv(
    "plantvillage_analysis/high_confidence_errors.csv",
    index=False
)

print("\nSaved high-confidence errors successfully.")
