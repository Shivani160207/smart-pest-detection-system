
import json
import time
from pathlib import Path

import torch
import pandas as pd
import matplotlib.pyplot as plt

from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# -------------------------------
# 1. CONFIGURATION
# -------------------------------

DATA_DIR = Path("dataset/PlantVillage/val")
MODEL_PATH = Path("models/plant_disease_resnet18_candidate.pth")
CLASSES_PATH = Path("models/disease_classes_candidate.json")

OUTPUT_DIR = Path("plantvillage_analysis")
OUTPUT_DIR.mkdir(exist_ok=True)

BATCH_SIZE = 16
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("Device:", DEVICE)

# -------------------------------
# 2. LOAD CLASS NAMES
# -------------------------------

with open(CLASSES_PATH, "r") as f:
    class_names = json.load(f)

# -------------------------------
# 3. IMAGE TRANSFORMATIONS
# -------------------------------

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

# -------------------------------
# 4. LOAD DATASET
# -------------------------------

dataset = datasets.ImageFolder(
    root=str(DATA_DIR),
    transform=transform
)

print("Total images:", len(dataset))
print("Dataset classes:", len(dataset.classes))
print("Model classes:", len(class_names))

if dataset.classes != class_names:
    raise ValueError(
        "Class mismatch! Check the class names and their order."
    )

loader = DataLoader(
    dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

# -------------------------------
# 5. LOAD RESNET-18 MODEL
# -------------------------------

model = models.resnet18(weights=None)
model.fc = torch.nn.Linear(
    model.fc.in_features,
    len(class_names)
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location=DEVICE
)

if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
    checkpoint = checkpoint["model_state_dict"]
elif isinstance(checkpoint, dict) and "state_dict" in checkpoint:
    checkpoint = checkpoint["state_dict"]

# Handle checkpoints saved using DataParallel
if any(k.startswith("module.") for k in checkpoint.keys()):
    checkpoint = {
        k.replace("module.", "", 1): v
        for k, v in checkpoint.items()
    }

model.load_state_dict(checkpoint)
model.to(DEVICE)
model.eval()

print("Candidate model loaded successfully!")

# -------------------------------
# 6. MODEL EVALUATION
# -------------------------------

y_true = []
y_pred = []

start_time = time.time()

with torch.no_grad():

    for batch_idx, (images, labels) in enumerate(loader):

        images = images.to(DEVICE)
        labels = labels.to(DEVICE)

        outputs = model(images)
        predictions = torch.argmax(outputs, dim=1)

        y_true.extend(labels.cpu().numpy())
        y_pred.extend(predictions.cpu().numpy())

        if (batch_idx + 1) % 50 == 0:
            print(
                f"Processed {batch_idx + 1}/{len(loader)} batches"
            )

elapsed = (time.time() - start_time) / 60

# -------------------------------
# 7. CALCULATE METRICS
# -------------------------------

accuracy = accuracy_score(y_true, y_pred)

report = classification_report(
    y_true,
    y_pred,
    labels=list(range(len(class_names))),
    target_names=class_names,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()

report_df.to_csv(
    OUTPUT_DIR / "classification_report.csv"
)

cm = confusion_matrix(
    y_true,
    y_pred,
    labels=list(range(len(class_names)))
)

# -------------------------------
# 8. SAVE CONFUSION MATRIX
# -------------------------------

plt.figure(figsize=(22, 18))

plt.imshow(cm, interpolation="nearest")
plt.title("PlantVillage Confusion Matrix")
plt.colorbar()

plt.xticks(
    range(len(class_names)),
    class_names,
    rotation=90,
    fontsize=6
)

plt.yticks(
    range(len(class_names)),
    class_names,
    fontsize=6
)

plt.xlabel("Predicted Class")
plt.ylabel("Actual Class")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "confusion_matrix.png",
    dpi=300
)

plt.close()

# -------------------------------
# 9. SAVE PER-CLASS ACCURACY
# -------------------------------

per_class = []

for i, name in enumerate(class_names):

    total = sum(1 for x in y_true if x == i)
    correct = sum(
        1 for actual, predicted in zip(y_true, y_pred)
        if actual == i and predicted == i
    )

    class_accuracy = (
        correct / total * 100 if total else 0
    )

    per_class.append({
        "Class": name,
        "Correct": correct,
        "Total": total,
        "Accuracy (%)": round(class_accuracy, 2)
    })

per_class_df = pd.DataFrame(per_class)

per_class_df.to_csv(
    OUTPUT_DIR / "per_class_accuracy.csv",
    index=False
)

# -------------------------------
# 10. FINAL RESULTS
# -------------------------------

correct = sum(
    1 for actual, predicted in zip(y_true, y_pred)
    if actual == predicted
)

incorrect = len(y_true) - correct

print("\n========== PLANTVILLAGE RESULTS ==========")

print("Total images:", len(y_true))
print("Correct predictions:", correct)
print("Incorrect predictions:", incorrect)

print(f"Accuracy: {accuracy * 100:.2f}%")
print(f"Elapsed time: {elapsed:.2f} minutes")

print("\nClassification Report:")
print(classification_report(
    y_true,
    y_pred,
    target_names=class_names,
    zero_division=0
))

print("\nFiles saved in:", OUTPUT_DIR)
print("==========================================")

