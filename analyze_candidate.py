
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)

# --------------------------------------------------
# PATHS
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

VAL_DIR = (
    BASE_DIR
    / "dataset"
    / "New Plant Diseases Dataset(Augmented)"
    / "valid"
)

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "plant_disease_resnet18_candidate.pth"
)

CLASSES_PATH = (
    BASE_DIR
    / "models"
    / "disease_classes_candidate.json"
)

OUTPUT_DIR = BASE_DIR / "candidate_analysis"
OUTPUT_DIR.mkdir(exist_ok=True)

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------
BATCH_SIZE = 4
DEVICE = torch.device("cpu")
torch.set_num_threads(2)

# --------------------------------------------------
# VALIDATE PATHS
# --------------------------------------------------
for path in [VAL_DIR, MODEL_PATH, CLASSES_PATH]:
    if not path.exists():
        raise FileNotFoundError(f"File/folder not found: {path}")

# --------------------------------------------------
# PREPROCESSING
# Must match candidate validation preprocessing.
# --------------------------------------------------
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

# --------------------------------------------------
# LOAD DATASET AND CLASS MAPPING
# --------------------------------------------------
print("Loading validation dataset...")

dataset = datasets.ImageFolder(
    str(VAL_DIR),
    transform=transform
)

loader = DataLoader(
    dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

with open(CLASSES_PATH, "r", encoding="utf-8") as file:
    class_names = json.load(file)

if dataset.classes != class_names:
    raise ValueError(
        "Validation classes do not match candidate class mapping."
    )

print("Images:", len(dataset))
print("Classes:", len(class_names))

# --------------------------------------------------
# LOAD CANDIDATE MODEL
# --------------------------------------------------
print("Loading candidate ResNet-18...")

model = models.resnet18(weights=None)
model.fc = nn.Linear(model.fc.in_features, len(class_names))

state_dict = torch.load(
    MODEL_PATH,
    map_location="cpu",
    weights_only=True
)

if "model_state_dict" in state_dict:
    state_dict = state_dict["model_state_dict"]

model.load_state_dict(state_dict)
model.to(DEVICE)
model.eval()

# --------------------------------------------------
# PREDICT ALL VALIDATION IMAGES
# --------------------------------------------------
actual = []
predicted = []
start_time = time.time()

print("\nEvaluating candidate model...")

with torch.inference_mode():
    for batch_no, (images, labels) in enumerate(loader, start=1):
        outputs = model(images.to(DEVICE))
        predictions = outputs.argmax(dim=1).cpu().numpy()

        actual.extend(labels.numpy().tolist())
        predicted.extend(predictions.tolist())

        if batch_no % 100 == 0 or batch_no == len(loader):
            print(
                f"Progress: {batch_no}/{len(loader)} batches",
                flush=True
            )

y_true = np.asarray(actual)
y_pred = np.asarray(predicted)

# --------------------------------------------------
# OVERALL RESULTS
# --------------------------------------------------
accuracy = accuracy_score(y_true, y_pred)

print("\nOverall accuracy:", f"{accuracy * 100:.2f}%")

# --------------------------------------------------
# CLASSIFICATION REPORT
# --------------------------------------------------
report = classification_report(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
    target_names=class_names,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()
report_df.to_csv(OUTPUT_DIR / "classification_report.csv")

# --------------------------------------------------
# PER-CLASS ACCURACY
# --------------------------------------------------
cm = confusion_matrix(
    y_true,
    y_pred,
    labels=list(range(len(class_names)))
)

totals = cm.sum(axis=1)
correct = np.diag(cm)

class_accuracy = np.divide(
    correct,
    totals,
    out=np.zeros(len(class_names), dtype=float),
    where=totals != 0
) * 100

accuracy_df = pd.DataFrame({
    "class_name": class_names,
    "total_images": totals,
    "correct_predictions": correct,
    "incorrect_predictions": totals - correct,
    "accuracy_percent": class_accuracy
})

accuracy_df = accuracy_df.sort_values("accuracy_percent")

accuracy_df.to_csv(
    OUTPUT_DIR / "per_class_accuracy.csv",
    index=False
)

print("\n10 CLASSES WITH LOWEST ACCURACY")
print(
    accuracy_df.head(10).to_string(
        index=False,
        formatters={"accuracy_percent": "{:.2f}%".format}
    )
)

# --------------------------------------------------
# CONFUSION MATRIX
# --------------------------------------------------
fig, ax = plt.subplots(figsize=(24, 24))

display = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=class_names
)

display.plot(
    ax=ax,
    xticks_rotation=90,
    include_values=False,
    colorbar=False
)

ax.set_title("Candidate Model - Confusion Matrix")
fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "confusion_matrix.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close(fig)

# --------------------------------------------------
# PER-CLASS ACCURACY CHART
# --------------------------------------------------
chart_df = accuracy_df.sort_values("accuracy_percent")

fig, ax = plt.subplots(figsize=(12, 14))
ax.barh(chart_df["class_name"], chart_df["accuracy_percent"])
ax.set_xlabel("Accuracy (%)")
ax.set_title("Candidate Model - Per-Class Accuracy")
ax.set_xlim(0, 100)
fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "per_class_accuracy.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close(fig)

# --------------------------------------------------
# INCORRECT PREDICTIONS
# --------------------------------------------------
wrong_indices = np.flatnonzero(y_true != y_pred)

wrong_df = pd.DataFrame({
    "image_path": [
        str(dataset.samples[i][0])
        for i in wrong_indices
    ],
    "actual_class": [
        class_names[y_true[i]]
        for i in wrong_indices
    ],
    "predicted_class": [
        class_names[y_pred[i]]
        for i in wrong_indices
    ]
})

wrong_df.to_csv(
    OUTPUT_DIR / "incorrect_predictions.csv",
    index=False
)

# --------------------------------------------------
# MOST CONFUSED PAIRS
# --------------------------------------------------
pairs = (
    wrong_df.groupby(["actual_class", "predicted_class"])
    .size()
    .reset_index(name="error_count")
    .sort_values("error_count", ascending=False)
)

pairs.to_csv(
    OUTPUT_DIR / "confused_class_pairs.csv",
    index=False
)

print("\nTOP 10 CONFUSED CLASS PAIRS")
print(pairs.head(10).to_string(index=False))

print("\nAnalysis completed.")
print(f"Results saved in: {OUTPUT_DIR.resolve()}")
print(f"Elapsed time: {(time.time() - start_time) / 60:.2f} minutes")
