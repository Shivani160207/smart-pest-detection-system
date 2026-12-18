
import json
import time
from pathlib import Path

import torch
import pandas as pd
import numpy as np

from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader

# --------------------------------
# CONFIGURATION
# --------------------------------

DATA_DIR = Path("dataset/PlantVillage/val")
MODEL_PATH = Path("models/plant_disease_resnet18_candidate.pth")
CLASSES_PATH = Path("models/disease_classes_candidate.json")

OUTPUT_DIR = Path("plantvillage_analysis")
OUTPUT_DIR.mkdir(exist_ok=True)

DEVICE = torch.device("cpu")
torch.set_num_threads(4)

# --------------------------------
# LOAD CLASSES
# --------------------------------

with open(CLASSES_PATH, "r") as f:
    classes = json.load(f)

# --------------------------------
# TRANSFORM
# --------------------------------

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

dataset = datasets.ImageFolder(
    DATA_DIR,
    transform=transform
)

if dataset.classes != classes:
    raise ValueError("Class order mismatch!")

loader = DataLoader(
    dataset,
    batch_size=32,
    shuffle=False,
    num_workers=0
)

# --------------------------------
# LOAD MODEL
# --------------------------------

model = models.resnet18(weights=None)
model.fc = torch.nn.Linear(
    model.fc.in_features,
    len(classes)
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location=DEVICE,
    weights_only=True
)

if "model_state_dict" in checkpoint:
    checkpoint = checkpoint["model_state_dict"]
elif "state_dict" in checkpoint:
    checkpoint = checkpoint["state_dict"]

if any(k.startswith("module.") for k in checkpoint):
    checkpoint = {
        k.replace("module.", "", 1): v
        for k, v in checkpoint.items()
    }

model.load_state_dict(checkpoint)
model.to(DEVICE)
model.eval()

# --------------------------------
# COLLECT ALL PREDICTIONS
# --------------------------------

all_probs = []
all_labels = []
all_preds = []

start = time.time()

with torch.inference_mode():

    for i, (images, labels) in enumerate(loader):

        outputs = model(images)
        probs = torch.softmax(outputs, dim=1)

        predictions = probs.argmax(dim=1)

        all_probs.append(probs.numpy())
        all_labels.extend(labels.numpy())
        all_preds.extend(predictions.numpy())

        if (i + 1) % 25 == 0:
            print(f"Processed {i + 1}/{len(loader)} batches")

all_probs = np.concatenate(all_probs)
all_labels = np.array(all_labels)
all_preds = np.array(all_preds)

# --------------------------------
# TOP-PREDICTION CONFIDENCE
# --------------------------------

confidence = all_probs.max(axis=1)
correct = (all_preds == all_labels).astype(int)

# --------------------------------
# EXPECTED CALIBRATION ERROR
# --------------------------------

bin_edges = np.linspace(0, 1, 11)

bin_ids = np.digitize(
    confidence,
    bin_edges[1:-1]
)

ece = 0.0
calibration_rows = []

for b in range(10):

    mask = bin_ids == b

    if mask.sum() == 0:
        continue

    avg_confidence = confidence[mask].mean()
    avg_accuracy = correct[mask].mean()
    count = mask.sum()

    ece += (
        count / len(correct)
    ) * abs(avg_accuracy - avg_confidence)

    calibration_rows.append({
        "Confidence Range": (
            f"{bin_edges[b]:.1f}-{bin_edges[b+1]:.1f}"
        ),
        "Number of Images": int(count),
        "Average Confidence (%)": round(
            avg_confidence * 100, 2
        ),
        "Actual Accuracy (%)": round(
            avg_accuracy * 100, 2
        )
    })

# --------------------------------
# BRIER SCORE
# --------------------------------

one_hot = np.eye(len(classes))[all_labels]

brier_score = np.mean(
    np.sum((all_probs - one_hot) ** 2, axis=1)
)

# --------------------------------
# NEGATIVE LOG LIKELIHOOD
# --------------------------------

nll = -np.mean(
    np.log(
        np.clip(
            all_probs[np.arange(len(all_labels)), all_labels],
            1e-12,
            1.0
        )
    )
)

# --------------------------------
# SAVE RESULTS
# --------------------------------

calibration_df = pd.DataFrame(calibration_rows)

calibration_df.to_csv(
    OUTPUT_DIR / "calibration_report.csv",
    index=False
)

prediction_df = pd.DataFrame({
    "Actual Class": [classes[x] for x in all_labels],
    "Predicted Class": [classes[x] for x in all_preds],
    "Confidence (%)": np.round(confidence * 100, 2),
    "Correct": correct
})

prediction_df.to_csv(
    OUTPUT_DIR / "all_predictions.csv",
    index=False
)

# --------------------------------
# FINAL REPORT
# --------------------------------

print("\n========== CALIBRATION RESULTS ==========")

print("Total images:", len(all_labels))
print("Accuracy:", round(correct.mean() * 100, 2), "%")
print("Average confidence:", round(confidence.mean() * 100, 2), "%")

print("Expected Calibration Error:", round(ece, 4))
print("Multiclass Brier Score:", round(brier_score, 4))
print("Negative Log-Likelihood:", round(nll, 4))

print("\nCalibration by confidence interval:")
print(calibration_df.to_string(index=False))

print("\nElapsed time:", round((time.time() - start) / 60, 2), "minutes")
print("Saved results in:", OUTPUT_DIR)
