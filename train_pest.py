
import json
import copy
import random
from pathlib import Path
from collections import Counter

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import datasets, transforms, models
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)
from tqdm import tqdm


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "dataset" / "IP102"
IMAGE_DIR = DATA_DIR / "images"
MODEL_DIR = BASE_DIR / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_FILE = DATA_DIR / "train.txt"
VAL_FILE = DATA_DIR / "val.txt"
CLASS_FILE = DATA_DIR / "classes.txt"

MODEL_PATH = MODEL_DIR / "pest_resnet18.pth"
CLASS_PATH = MODEL_DIR / "pest_classes.json"

IMAGE_SIZE = 224
BATCH_SIZE = 16
EPOCHS_HEAD = 2
EPOCHS_FINE = 5

NUM_CLASSES = 102
LEARNING_RATE_HEAD = 0.001
LEARNING_RATE_FINE = 0.0001

NUM_WORKERS = 0  # Recommended for Windows

SEED = 42

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

print("Device:", DEVICE)


# ==========================================
# 2. LOAD CLASS NAMES
# ==========================================

def load_class_names():

    classes = {}

    with open(CLASS_FILE, "r", encoding="utf-8") as file:

        for line in file:

            parts = line.strip().split(maxsplit=1)

            if len(parts) != 2:
                continue

            original_id = int(parts[0])
            pest_name = parts[1].strip()

            # Official IDs: 1 to 102
            # Model IDs: 0 to 101
            classes[original_id - 1] = pest_name

    if len(classes) != NUM_CLASSES:
        raise ValueError(
            f"Expected {NUM_CLASSES} classes, found {len(classes)}"
        )

    return [classes[i] for i in range(NUM_CLASSES)]


CLASS_NAMES = load_class_names()

with open(CLASS_PATH, "w", encoding="utf-8") as file:
    json.dump(CLASS_NAMES, file, indent=4)

print("Loaded classes:", len(CLASS_NAMES))


# ==========================================
# 3. CUSTOM IP102 DATASET
# ==========================================

class IP102Dataset(Dataset):

    def __init__(self, annotation_file, transform=None):

        self.image_dir = IMAGE_DIR
        self.transform = transform
        self.samples = []

        with open(annotation_file, "r", encoding="utf-8") as file:

            for line in file:

                parts = line.strip().split()

                if len(parts) != 2:
                    continue

                filename = parts[0]
                label = int(parts[1])

                if not 0 <= label < NUM_CLASSES:
                    raise ValueError(
                        f"Invalid class label: {label}"
                    )

                image_path = self.image_dir / filename

                if not image_path.is_file():
                    raise FileNotFoundError(image_path)

                self.samples.append((image_path, label))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):

        image_path, label = self.samples[index]

        with Image.open(image_path) as image:
            image = image.convert("RGB")

        if self.transform:
            image = self.transform(image)

        return image, label


# ==========================================
# 4. IMAGE TRANSFORMS
# ==========================================

train_transform = transforms.Compose([

    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.RandomHorizontalFlip(),

    transforms.RandomRotation(15),

    transforms.ColorJitter(
        brightness=0.2,
        contrast=0.2,
        saturation=0.2
    ),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


val_transform = transforms.Compose([

    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ==========================================
# 5. LOAD DATASETS
# ==========================================

train_dataset = IP102Dataset(
    TRAIN_FILE,
    transform=train_transform
)

val_dataset = IP102Dataset(
    VAL_FILE,
    transform=val_transform
)

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=NUM_WORKERS,
    pin_memory=torch.cuda.is_available()
)

val_loader = DataLoader(
    val_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=NUM_WORKERS,
    pin_memory=torch.cuda.is_available()
)

print("Training images:", len(train_dataset))
print("Validation images:", len(val_dataset))


# ==========================================
# 6. CLASS WEIGHTS
# ==========================================

class_counts = Counter(
    label for _, label in train_dataset.samples
)

counts = torch.tensor(
    [class_counts[i] for i in range(NUM_CLASSES)],
    dtype=torch.float32
)

# Square-root inverse frequency weighting.
# This avoids extreme weights for rare classes.
class_weights = torch.sqrt(
    counts.sum() / (NUM_CLASSES * counts)
)

class_weights = class_weights / class_weights.mean()

class_weights = class_weights.to(DEVICE)


# ==========================================
# 7. LOAD RESNET-18
# ==========================================

try:
    weights = models.ResNet18_Weights.DEFAULT
    model = models.resnet18(weights=weights)

except Exception as error:
    raise RuntimeError(
        "Could not load pretrained ResNet-18 weights. "
        "Check your internet connection or pretrained weight cache."
    ) from error


# Freeze the backbone initially.
for parameter in model.parameters():
    parameter.requires_grad = False


# Replace final layer.
model.fc = nn.Linear(
    model.fc.in_features,
    NUM_CLASSES
)

model = model.to(DEVICE)


# ==========================================
# 8. LOSS FUNCTION
# ==========================================

criterion = nn.CrossEntropyLoss(
    weight=class_weights
)


# ==========================================
# 9. TRAINING FUNCTION
# ==========================================

def train_one_epoch(model, loader, optimizer):

    model.train()

    running_loss = 0.0
    correct = 0
    total = 0

    progress = tqdm(loader, desc="Training")

    for images, labels in progress:

        images = images.to(DEVICE)
        labels = labels.to(DEVICE)

        optimizer.zero_grad()

        outputs = model(images)

        loss = criterion(outputs, labels)

        loss.backward()

        optimizer.step()

        running_loss += loss.item() * images.size(0)

        predictions = outputs.argmax(dim=1)

        correct += (predictions == labels).sum().item()
        total += labels.size(0)

        progress.set_postfix(
            loss=f"{loss.item():.4f}"
        )

    epoch_loss = running_loss / total
    epoch_accuracy = correct / total

    return epoch_loss, epoch_accuracy


# ==========================================
# 10. VALIDATION FUNCTION
# ==========================================

def validate(model, loader):

    model.eval()

    running_loss = 0.0

    all_labels = []
    all_predictions = []

    with torch.no_grad():

        for images, labels in tqdm(
            loader,
            desc="Validation"
        ):

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)

            loss = criterion(outputs, labels)

            running_loss += loss.item() * images.size(0)

            predictions = outputs.argmax(dim=1)

            all_labels.extend(labels.cpu().tolist())
            all_predictions.extend(predictions.cpu().tolist())

    val_loss = running_loss / len(loader.dataset)

    accuracy = accuracy_score(
        all_labels,
        all_predictions
    )

    precision = precision_score(
        all_labels,
        all_predictions,
        average="macro",
        zero_division=0
    )

    recall = recall_score(
        all_labels,
        all_predictions,
        average="macro",
        zero_division=0
    )

    f1 = f1_score(
        all_labels,
        all_predictions,
        average="macro",
        zero_division=0
    )

    return val_loss, accuracy, precision, recall, f1


# ==========================================
# 11. MODEL SAVING
# ==========================================

best_f1 = -1.0
best_state = None


def save_best_model(model, epoch, score):

    checkpoint = {
        "model_state_dict": model.state_dict(),
        "num_classes": NUM_CLASSES,
        "image_size": IMAGE_SIZE,
        "best_epoch": epoch,
        "validation_macro_f1": score
    }

    torch.save(checkpoint, MODEL_PATH)

    print("Best model saved:", MODEL_PATH)


# ==========================================
# 12. TRAIN CLASSIFICATION HEAD
# ==========================================

print("\nPHASE 1: TRAINING CLASSIFICATION HEAD")

optimizer = torch.optim.Adam(
    model.fc.parameters(),
    lr=LEARNING_RATE_HEAD
)

for epoch in range(EPOCHS_HEAD):

    print(f"\nHead Epoch {epoch + 1}/{EPOCHS_HEAD}")

    train_loss, train_acc = train_one_epoch(
        model,
        train_loader,
        optimizer
    )

    val_loss, val_acc, precision, recall, f1 = validate(
        model,
        val_loader
    )

    print(
        f"Train Loss: {train_loss:.4f} | "
        f"Train Accuracy: {train_acc:.4f}"
    )

    print(
        f"Validation Loss: {val_loss:.4f} | "
        f"Accuracy: {val_acc:.4f} | "
        f"Macro Precision: {precision:.4f} | "
        f"Macro Recall: {recall:.4f} | "
        f"Macro F1: {f1:.4f}"
    )

    if f1 > best_f1:
        best_f1 = f1
        save_best_model(model, epoch + 1, f1)


# ==========================================
# 13. FINE-TUNE LAYER 4
# ==========================================

print("\nPHASE 2: FINE-TUNING RESNET-18")

for parameter in model.layer4.parameters():
    parameter.requires_grad = True

optimizer = torch.optim.Adam(
    [
        {
            "params": model.layer4.parameters(),
            "lr": LEARNING_RATE_FINE
        },
        {
            "params": model.fc.parameters(),
            "lr": LEARNING_RATE_FINE
        }
    ]
)

scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
    optimizer,
    mode="max",
    factor=0.5,
    patience=1
)

for epoch in range(EPOCHS_FINE):

    print(f"\nFine-tuning Epoch {epoch + 1}/{EPOCHS_FINE}")

    train_loss, train_acc = train_one_epoch(
        model,
        train_loader,
        optimizer
    )

    val_loss, val_acc, precision, recall, f1 = validate(
        model,
        val_loader
    )

    scheduler.step(f1)

    print(
        f"Train Loss: {train_loss:.4f} | "
        f"Train Accuracy: {train_acc:.4f}"
    )

    print(
        f"Validation Loss: {val_loss:.4f} | "
        f"Accuracy: {val_acc:.4f} | "
        f"Macro Precision: {precision:.4f} | "
        f"Macro Recall: {recall:.4f} | "
        f"Macro F1: {f1:.4f}"
    )

    if f1 > best_f1:
        best_f1 = f1
        save_best_model(
            model,
            EPOCHS_HEAD + epoch + 1,
            f1
        )


print("\n===================================")
print("PEST MODEL TRAINING COMPLETED")
print("Best Validation Macro F1:", best_f1)
print("Model:", MODEL_PATH)
print("Classes:", CLASS_PATH)
print("===================================")
