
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
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
    accuracy_score
)

# ==================================================
# 1. CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = (
    BASE_DIR
    / "dataset"
    / "New Plant Diseases Dataset(Augmented)"
    / "valid"
)

MODEL_PATH = BASE_DIR / "models" / "plant_disease_resnet18.pth"
CLASSES_PATH = BASE_DIR / "models" / "disease_classes.json"

OUTPUT_DIR = BASE_DIR / "model_analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BATCH_SIZE = 4
IMAGE_SIZE = 224
DEVICE = torch.device("cpu")

torch.set_num_threads(2)

print("=" * 60)
print("PLANT DISEASE MODEL ANALYSIS")
print("=" * 60)

# ==================================================
# 2. CHECK FILES
# ==================================================

for path in [DATA_DIR, MODEL_PATH, CLASSES_PATH]:
    if not path.exists():
        raise FileNotFoundError(f"Required path not found: {path}")

# ==================================================
# 3. PREPROCESSING
# ==================================================

transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

# ==================================================
# 4. LOAD VALIDATION DATASET
# ==================================================

print("\nLoading validation images...")

dataset = datasets.ImageFolder(
    root=str(DATA_DIR),
    transform=transform
)

loader = DataLoader(
    dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

class_names = dataset.classes

with open(CLASSES_PATH, "r", encoding="utf-8") as file:
    saved_classes = json.load(file)

if isinstance(saved_classes, dict):
    saved_classes = [
        saved_classes[str(i)] if str(i) in saved_classes
        else saved_classes[i]
        for i in range(len(saved_classes))
    ]

if class_names != saved_classes:
    raise ValueError(
        "Dataset classes do not match the model's saved class order. "
        "Do not calculate the report until this is resolved."
    )

print(f"Images: {len(dataset)}")
print(f"Classes: {len(class_names)}")

# ==================================================
# 5. LOAD TRAINED MODEL
# ==================================================

print("\nLoading trained ResNet-18 model...")

model = models.resnet18(weights=None)
model.fc = nn.Linear(model.fc.in_features, len(class_names))

checkpoint = torch.load(
    MODEL_PATH,
    map_location="cpu",
    weights_only=True
)

if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
    checkpoint = checkpoint["model_state_dict"]

model.load_state_dict(checkpoint)
model.to(DEVICE)
model.eval()

print("Model loaded successfully.")

# ==================================================
# 6. GENERATE PREDICTIONS
# ==================================================

all_labels = []
all_predictions = []

start_time = time.time()
total_batches = len(loader)

print("\nAnalyzing images...")

with torch.inference_mode():
    for batch_index, (images, labels) in enumerate(loader, start=1):
        images = images.to(DEVICE)

        outputs = model(images)
        predictions = outputs.argmax(dim=1)

        all_labels.extend(labels.numpy().tolist())
        all_predictions.extend(predictions.cpu().numpy().tolist())

        if batch_index % 100 == 0 or batch_index == total_batches:
            print(
                f"Progress: {batch_index}/{total_batches} batches",
                flush=True
            )

y_true = np.asarray(all_labels)
y_pred = np.asarray(all_predictions)

# ==================================================
# 7. OVERALL METRICS
# ==================================================

overall_accuracy = accuracy_score(y_true, y_pred)

print("\n" + "=" * 60)
print("OVERALL RESULTS")
print("=" * 60)
print(f"Images evaluated: {len(y_true)}")
print(f"Overall accuracy: {overall_accuracy * 100:.2f}%")

# ==================================================
# 8. CLASSIFICATION REPORT
# ==================================================

report_text = classification_report(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
    target_names=class_names,
    digits=4,
    zero_division=0
)

print("\nCLASSIFICATION REPORT")
print(report_text)

report_dict = classification_report(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
    target_names=class_names,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report_dict).transpose()
report_df.to_csv(OUTPUT_DIR / "classification_report.csv")

# ==================================================
# 9. PER-CLASS ACCURACY
# ==================================================

cm = confusion_matrix(
    y_true,
    y_pred,
    labels=list(range(len(class_names)))
)

class_totals = cm.sum(axis=1)
class_correct = np.diag(cm)

per_class_accuracy = np.divide(
    class_correct,
    class_totals,
    out=np.zeros(len(class_names), dtype=float),
    where=class_totals != 0
)

accuracy_df = pd.DataFrame({
    "class_name": class_names,
    "total_images": class_totals,
    "correct_predictions": class_correct,
    "incorrect_predictions": class_totals - class_correct,
    "accuracy_percent": per_class_accuracy * 100
})

accuracy_df = accuracy_df.sort_values(
    "accuracy_percent",
    ascending=True
)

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

# ==================================================
# 10. SAVE CONFUSION MATRIX
# ==================================================

print("\nGenerating confusion matrix...")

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

ax.set_title("Plant Disease Classification Confusion Matrix")
fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "confusion_matrix.png",
    dpi=180,
    bbox_inches="tight"
)

plt.close(fig)

# ==================================================
# 11. SAVE PER-CLASS ACCURACY CHART
# ==================================================

chart_df = accuracy_df.sort_values(
    "accuracy_percent",
    ascending=True
)

fig, ax = plt.subplots(figsize=(12, 14))

ax.barh(
    chart_df["class_name"],
    chart_df["accuracy_percent"]
)

ax.set_xlabel("Accuracy (%)")
ax.set_ylabel("Plant disease class")
ax.set_title("Per-Class Plant Disease Accuracy")
ax.set_xlim(0, 100)

fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "per_class_accuracy.png",
    dpi=180,
    bbox_inches="tight"
)

plt.close(fig)

# ==================================================
# 12. SAVE WRONG PREDICTIONS
# ==================================================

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

# ==================================================
# 13. FINISHED
# ==================================================

print("\n" + "=" * 60)
print("ANALYSIS COMPLETED")
print("=" * 60)

print(f"Accuracy: {overall_accuracy * 100:.2f}%")
print(f"Time: {(time.time() - start_time) / 60:.2f} minutes")
print(f"\nAll results saved in:\n{OUTPUT_DIR}")

print("\nGenerated files:")
for filename in [
    "classification_report.csv",
    "per_class_accuracy.csv",
    "confusion_matrix.png",
    "per_class_accuracy.png",
    "incorrect_predictions.csv"
]:
    print(f" - {filename}")

print("=" * 60)
