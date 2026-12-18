
import json
import time
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

# --------------------------------------------------
# 1. Project paths
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = (
    BASE_DIR
    / "dataset"
    / "New Plant Diseases Dataset(Augmented)"
    / "valid"
)

MODEL_PATH = BASE_DIR / "models" / "plant_disease_resnet18.pth"
CLASSES_PATH = BASE_DIR / "models" / "disease_classes.json"

# --------------------------------------------------
# 2. Evaluation settings
# --------------------------------------------------
BATCH_SIZE = 4
IMAGE_SIZE = 224
DEVICE = torch.device("cpu")

torch.set_num_threads(2)

print("=" * 55)
print("PLANT DISEASE MODEL EVALUATION")
print("=" * 55)
print(f"Device: {DEVICE}")
print(f"Batch size: {BATCH_SIZE}")

# --------------------------------------------------
# 3. Verify required files
# --------------------------------------------------
if not DATA_DIR.exists():
    raise FileNotFoundError(f"Validation folder not found: {DATA_DIR}")

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

if not CLASSES_PATH.exists():
    raise FileNotFoundError(f"Class file not found: {CLASSES_PATH}")

# --------------------------------------------------
# 4. Image preprocessing
# --------------------------------------------------
transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

# --------------------------------------------------
# 5. Load validation dataset
# --------------------------------------------------
print("\nLoading validation dataset...")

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

print(f"Validation images: {len(dataset)}")
print(f"Dataset classes: {len(dataset.classes)}")

# --------------------------------------------------
# 6. Load saved class names
# --------------------------------------------------
with open(CLASSES_PATH, "r", encoding="utf-8") as file:
    saved_classes = json.load(file)

if isinstance(saved_classes, dict):
    try:
        saved_classes = [
            saved_classes[str(i)]
            for i in range(len(saved_classes))
        ]
    except KeyError:
        saved_classes = [
            saved_classes[i]
            for i in range(len(saved_classes))
        ]

if dataset.classes != saved_classes:
    raise ValueError(
        "\nClass order mismatch!\n"
        "The evaluation dataset class order differs from "
        "the class order used to train the model.\n"
        "Do not calculate accuracy until this is resolved."
    )

# --------------------------------------------------
# 7. Create ResNet-18 model
# --------------------------------------------------
print("\nLoading trained model...")

model = models.resnet18(weights=None)

model.fc = nn.Linear(
    model.fc.in_features,
    len(saved_classes)
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location="cpu",
    weights_only=True
)

# Support either a plain state dictionary or a checkpoint.
if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
    checkpoint = checkpoint["model_state_dict"]

model.load_state_dict(checkpoint)

model = model.to(DEVICE)
model.eval()

print("Model loaded successfully.")

# --------------------------------------------------
# 8. Evaluate model
# --------------------------------------------------
correct = 0
total = 0
start_time = time.time()

total_batches = len(loader)

print("\nStarting evaluation...")
print("Please wait; do not close the terminal.\n")

try:
    with torch.inference_mode():
        for batch_index, (images, labels) in enumerate(loader, start=1):
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)
            predictions = outputs.argmax(dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

            if (
                batch_index % 100 == 0
                or batch_index == total_batches
            ):
                accuracy_so_far = 100 * correct / total

                elapsed = time.time() - start_time

                print(
                    f"Progress: {batch_index}/{total_batches} batches | "
                    f"Images: {total}/{len(dataset)} | "
                    f"Accuracy so far: {accuracy_so_far:.2f}% | "
                    f"Time: {elapsed / 60:.1f} min",
                    flush=True
                )

except KeyboardInterrupt:
    print("\nEvaluation was interrupted.")
    print("The accuracy below covers only the images processed so far.")

# --------------------------------------------------
# 9. Print results
# --------------------------------------------------
print("\n" + "=" * 55)
print("EVALUATION RESULTS")
print("=" * 55)

if total > 0:
    accuracy = 100 * correct / total

    print(f"Images evaluated: {total}/{len(dataset)}")
    print(f"Correct predictions: {correct}")
    print(f"Incorrect predictions: {total - correct}")
    print(f"Accuracy on evaluated images: {accuracy:.2f}%")

    if total < len(dataset):
        print("NOTE: This is a partial evaluation, not full-dataset accuracy.")
    else:
        print("Full validation dataset evaluated successfully.")
else:
    print("No images were evaluated.")

print(f"Elapsed time: {(time.time() - start_time) / 60:.2f} minutes")
print("=" * 55)
