
import json
from pathlib import Path

import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from PIL import Image
from torchvision import models, transforms
from torch.utils.data import Dataset, DataLoader

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)

# ======================================
# 1. CONFIGURATION
# ======================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "dataset" / "IP102"
IMAGE_DIR = DATA_DIR / "images"
MODEL_DIR = BASE_DIR / "models"

CHECKPOINT = MODEL_DIR / "pest_resnet18.pth"
CLASS_FILE = MODEL_DIR / "pest_classes.json"

OUTPUT_DIR = BASE_DIR / "pest_analysis"
OUTPUT_DIR.mkdir(exist_ok=True)

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

BATCH_SIZE = 16
NUM_CLASSES = 102
IMAGE_SIZE = 224

print("Device:", DEVICE)


# ======================================
# 2. LOAD CLASS NAMES
# ======================================

with open(CLASS_FILE, "r", encoding="utf-8") as file:
    class_names = json.load(file)

assert len(class_names) == NUM_CLASSES


# ======================================
# 3. TEST DATASET
# ======================================

class IP102TestDataset(Dataset):

    def __init__(self, annotation_file, transform):

        self.samples = []
        self.transform = transform

        with open(annotation_file, "r", encoding="utf-8") as file:

            for line in file:

                parts = line.strip().split()

                if len(parts) == 2:

                    filename = parts[0]
                    label = int(parts[1])

                    self.samples.append(
                        (IMAGE_DIR / filename, label)
                    )

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):

        image_path, label = self.samples[index]

        with Image.open(image_path) as image:
            image = image.convert("RGB")

        image = self.transform(image)

        return image, label, str(image_path)


transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

test_dataset = IP102TestDataset(
    DATA_DIR / "test.txt",
    transform
)

test_loader = DataLoader(
    test_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

print("Test images:", len(test_dataset))


# ======================================
# 4. LOAD BEST MODEL
# ======================================

model = models.resnet18(weights=None)

model.fc = nn.Linear(
    model.fc.in_features,
    NUM_CLASSES
)

checkpoint = torch.load(
    CHECKPOINT,
    map_location=DEVICE,
    weights_only=True
)

model.load_state_dict(
    checkpoint["model_state_dict"]
)

model = model.to(DEVICE)
model.eval()

print("Loaded best epoch:", checkpoint["best_epoch"])
print(
    "Best validation macro F1:",
    checkpoint["validation_macro_f1"]
)


# ======================================
# 5. TEST PREDICTIONS
# ======================================

y_true = []
y_pred = []
confidence_scores = []
image_paths = []

with torch.no_grad():

    for images, labels, paths in test_loader:

        images = images.to(DEVICE)

        outputs = model(images)

        probabilities = torch.softmax(outputs, dim=1)

        confidence, predictions = probabilities.max(dim=1)

        y_true.extend(labels.numpy().tolist())
        y_pred.extend(predictions.cpu().numpy().tolist())

        confidence_scores.extend(
            confidence.cpu().numpy().tolist()
        )

        image_paths.extend(paths)


# ======================================
# 6. PERFORMANCE METRICS
# ======================================

accuracy = accuracy_score(y_true, y_pred)

precision = precision_score(
    y_true, y_pred,
    average="macro",
    zero_division=0
)

recall = recall_score(
    y_true, y_pred,
    average="macro",
    zero_division=0
)

f1 = f1_score(
    y_true, y_pred,
    average="macro",
    zero_division=0
)

print("\n========== TEST RESULTS ==========")

print(f"Accuracy:  {accuracy * 100:.2f}%")
print(f"Precision: {precision * 100:.2f}%")
print(f"Recall:    {recall * 100:.2f}%")
print(f"Macro F1:  {f1 * 100:.2f}%")

# ======================================
# 7. CLASSIFICATION REPORT
# ======================================

report = classification_report(
    y_true,
    y_pred,
    labels=list(range(NUM_CLASSES)),
    target_names=class_names,
    output_dict=True,
    zero_division=0
)

report_df = pd.DataFrame(report).transpose()

report_df.to_csv(
    OUTPUT_DIR / "classification_report.csv"
)

# ======================================
# 8. PER-CLASS ACCURACY / RECALL
# ======================================

class_metrics = []

for class_id, class_name in enumerate(class_names):

    indices = [
        i for i, label in enumerate(y_true)
        if label == class_id
    ]

    correct = sum(
        y_true[i] == y_pred[i]
        for i in indices
    )

    total = len(indices)

    class_metrics.append({
        "class_id": class_id,
        "pest_name": class_name,
        "correct": correct,
        "total": total,
        "recall": correct / total if total else 0
    })

class_df = pd.DataFrame(class_metrics)

class_df.to_csv(
    OUTPUT_DIR / "per_class_metrics.csv",
    index=False
)

# ======================================
# 9. CONFUSION MATRIX
# ======================================

cm = confusion_matrix(
    y_true,
    y_pred,
    labels=list(range(NUM_CLASSES))
)

fig, ax = plt.subplots(figsize=(22, 20))

display = ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=class_names
)

display.plot(
    ax=ax,
    xticks_rotation="vertical",
    include_values=False,
    colorbar=False
)

plt.title("IP102 Pest Classification Confusion Matrix")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "confusion_matrix.png",
    dpi=200
)

plt.close()


# ======================================
# 10. INCORRECT PREDICTIONS
# ======================================

errors = []

for i in range(len(y_true)):

    if y_true[i] != y_pred[i]:

        errors.append({
            "image": image_paths[i],
            "actual_pest": class_names[y_true[i]],
            "predicted_pest": class_names[y_pred[i]],
            "confidence": confidence_scores[i]
        })

errors_df = pd.DataFrame(errors)

errors_df.to_csv(
    OUTPUT_DIR / "incorrect_predictions.csv",
    index=False
)


# ======================================
# 11. SAVE SUMMARY
# ======================================

summary = {
    "test_images": len(y_true),
    "accuracy": accuracy,
    "macro_precision": precision,
    "macro_recall": recall,
    "macro_f1": f1
}

with open(
    OUTPUT_DIR / "test_summary.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(summary, file, indent=4)


print("\nEvaluation completed!")

print("Results saved in:", OUTPUT_DIR)
print("Incorrect predictions:", len(errors))
print("===================================")
