
import json
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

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

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------
BATCH_SIZE = 4
DEVICE = torch.device("cpu")

torch.set_num_threads(2)

print("=" * 60)
print("CANDIDATE MODEL - FULL VALIDATION")
print("=" * 60)

# --------------------------------------------------
# CHECK FILES
# --------------------------------------------------
for path in [VAL_DIR, MODEL_PATH, CLASSES_PATH]:
    if not path.exists():
        raise FileNotFoundError(f"Required path not found: {path}")

# --------------------------------------------------
# PREPROCESSING
# Must match validation preprocessing during training.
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
# LOAD ALL VALIDATION IMAGES
# --------------------------------------------------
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
        "Class names/order mismatch between validation data "
        "and candidate model mapping."
    )

print("Validation images:", len(dataset))
print("Classes:", len(class_names))
print("Batch size:", BATCH_SIZE)

# --------------------------------------------------
# LOAD CANDIDATE MODEL
# --------------------------------------------------
print("\nLoading candidate ResNet-18...")

model = models.resnet18(weights=None)
model.fc = nn.Linear(
    model.fc.in_features,
    len(class_names)
)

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

print("Candidate model loaded successfully.")

# --------------------------------------------------
# EVALUATE
# --------------------------------------------------
correct = 0
total = 0
start_time = time.time()
total_batches = len(loader)

print("\nEvaluating all validation images...")
print("Please let the process finish.\n")

with torch.inference_mode():
    for batch_no, (images, labels) in enumerate(loader, start=1):
        images = images.to(DEVICE)
        labels = labels.to(DEVICE)

        outputs = model(images)
        predictions = outputs.argmax(dim=1)

        correct += (predictions == labels).sum().item()
        total += labels.size(0)

        if batch_no % 100 == 0 or batch_no == total_batches:
            accuracy = 100 * correct / total

            print(
                f"Progress: {batch_no}/{total_batches} | "
                f"Images: {total}/{len(dataset)} | "
                f"Accuracy so far: {accuracy:.2f}%",
                flush=True
            )

# --------------------------------------------------
# FINAL RESULTS
# --------------------------------------------------
accuracy = 100 * correct / total

print("\n" + "=" * 60)
print("CANDIDATE MODEL - FINAL RESULTS")
print("=" * 60)
print(f"Images evaluated: {total}/{len(dataset)}")
print(f"Correct predictions: {correct}")
print(f"Incorrect predictions: {total - correct}")
print(f"Full validation accuracy: {accuracy:.2f}%")
print(f"Elapsed time: {(time.time() - start_time) / 60:.2f} minutes")
print("=" * 60)

print("\nOriginal model baseline: 91.15%")
print("Candidate sampled validation result: 98.21%")
print("Compare models using the full validation result above.")
