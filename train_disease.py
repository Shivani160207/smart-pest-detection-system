
import json
import random
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch import optim
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms

# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = (
    BASE_DIR
    / "dataset"
    / "New Plant Diseases Dataset(Augmented)"
)

TRAIN_DIR = DATA_DIR / "train"
VAL_DIR = DATA_DIR / "valid"

MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Start with a balanced subset to keep CPU training manageable.
BATCH_SIZE = 8
EPOCHS = 3
MAX_IMAGES_PER_CLASS = 300
SEED = 42

MODEL_PATH = MODEL_DIR / "plant_disease_resnet18_candidate.pth"
CLASSES_PATH = MODEL_DIR / "disease_classes_candidate.json"

random.seed(SEED)
torch.manual_seed(SEED)

device = torch.device("cpu")

# Limit CPU threads to reduce excessive thread contention.
torch.set_num_threads(2)

print("=" * 60)
print("PLANT DISEASE MODEL - CANDIDATE TRAINING")
print("=" * 60)
print("Device:", device)

if not TRAIN_DIR.is_dir() or not VAL_DIR.is_dir():
    raise FileNotFoundError(
        f"Dataset folders not found:\n{TRAIN_DIR}\n{VAL_DIR}"
    )

# ==================================================
# IMAGE TRANSFORMS
# ==================================================

train_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(10),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

val_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

# Separate dataset instances for training and validation.
full_train = datasets.ImageFolder(
    str(TRAIN_DIR),
    transform=train_transform
)

full_val = datasets.ImageFolder(
    str(VAL_DIR),
    transform=val_transform
)

if full_train.classes != full_val.classes:
    raise ValueError(
        "Training and validation class names/order do not match."
    )

class_names = full_train.classes
num_classes = len(class_names)

# ==================================================
# BALANCED SAMPLING
# ==================================================

def choose_balanced_indices(dataset, limit_per_class, seed):
    rng = random.Random(seed)
    groups = {}

    for index, (_, label) in enumerate(dataset.samples):
        groups.setdefault(label, []).append(index)

    chosen = []

    for label in sorted(groups):
        indices = groups[label].copy()
        rng.shuffle(indices)
        chosen.extend(indices[:limit_per_class])

    rng.shuffle(chosen)
    return chosen


train_indices = choose_balanced_indices(
    full_train,
    MAX_IMAGES_PER_CLASS,
    SEED
)

val_indices = choose_balanced_indices(
    full_val,
    MAX_IMAGES_PER_CLASS,
    SEED
)

train_dataset = Subset(full_train, train_indices)
val_dataset = Subset(full_val, val_indices)

print("\nDataset summary")
print("Number of classes:", num_classes)
print("Available training images:", len(full_train))
print("Available validation images:", len(full_val))
print("Selected training images:", len(train_dataset))
print("Selected validation images:", len(val_dataset))

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=0
)

val_loader = DataLoader(
    val_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)

# ==================================================
# LOAD PRETRAINED RESNET-18
# ==================================================

weights_path = (
    Path.home()
    / ".cache"
    / "torch"
    / "hub"
    / "checkpoints"
    / "resnet18-f37072fd.pth"
)

if not weights_path.exists():
    raise FileNotFoundError(
        f"Cached pretrained weights not found: {weights_path}"
    )

print("\nLoading pretrained ResNet-18...")

model = models.resnet18(weights=None)

state_dict = torch.load(
    weights_path,
    map_location="cpu",
    weights_only=True
)

model.load_state_dict(state_dict)

# Freeze pretrained layers initially.
for parameter in model.parameters():
    parameter.requires_grad = False

# Fine-tune the final convolutional block.
for parameter in model.layer4.parameters():
    parameter.requires_grad = True

# Replace the classification head for the 38 plant classes.
model.fc = nn.Linear(
    model.fc.in_features,
    num_classes
)

model = model.to(device)

criterion = nn.CrossEntropyLoss()

optimizer = optim.AdamW(
    [
        {
            "params": model.layer4.parameters(),
            "lr": 0.0001
        },
        {
            "params": model.fc.parameters(),
            "lr": 0.0005
        }
    ],
    weight_decay=0.0001
)

scheduler = optim.lr_scheduler.StepLR(
    optimizer,
    step_size=2,
    gamma=0.3
)

# ==================================================
# TRAINING AND VALIDATION
# ==================================================

best_accuracy = -1.0

# Save the candidate class mapping separately.
with open(CLASSES_PATH, "w", encoding="utf-8") as file:
    json.dump(class_names, file, indent=2)

print("\nStarting training...")

for epoch in range(EPOCHS):
    epoch_start = time.time()

    # ---------------- TRAIN ----------------
    model.train()

    train_loss_sum = 0.0
    train_correct = 0
    train_total = 0

    for batch_no, (images, labels) in enumerate(
        train_loader, start=1
    ):
        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad(set_to_none=True)

        outputs = model(images)
        loss = criterion(outputs, labels)

        loss.backward()
        optimizer.step()

        train_loss_sum += loss.item() * labels.size(0)
        train_correct += (
            outputs.argmax(dim=1) == labels
        ).sum().item()
        train_total += labels.size(0)

        if batch_no % 100 == 0 or batch_no == len(train_loader):
            print(
                f"\rEpoch {epoch + 1}/{EPOCHS} "
                f"Training batch {batch_no}/{len(train_loader)}",
                end="",
                flush=True
            )

    train_loss = train_loss_sum / max(1, train_total)
    train_accuracy = 100 * train_correct / max(1, train_total)

    # ---------------- VALIDATE ----------------
    model.eval()

    val_loss_sum = 0.0
    val_correct = 0
    val_total = 0

    with torch.inference_mode():
        for images, labels in val_loader:
            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)
            loss = criterion(outputs, labels)

            val_loss_sum += loss.item() * labels.size(0)
            val_correct += (
                outputs.argmax(dim=1) == labels
            ).sum().item()
            val_total += labels.size(0)

    val_loss = val_loss_sum / max(1, val_total)
    val_accuracy = 100 * val_correct / max(1, val_total)

    scheduler.step()

    print("\n")
    print(f"Epoch {epoch + 1}/{EPOCHS}")
    print(f"Training loss: {train_loss:.4f}")
    print(f"Training accuracy: {train_accuracy:.2f}%")
    print(f"Validation loss: {val_loss:.4f}")
    print(f"Validation accuracy: {val_accuracy:.2f}%")
    print(
        f"Epoch time: {(time.time() - epoch_start) / 60:.1f} minutes"
    )

    # Save only the best candidate checkpoint.
    if val_accuracy > best_accuracy:
        best_accuracy = val_accuracy

        torch.save(model.state_dict(), MODEL_PATH)

        print("Best candidate checkpoint saved.")

print("\n" + "=" * 60)
print("CANDIDATE TRAINING COMPLETED")
print("=" * 60)
print(f"Best sampled validation accuracy: {best_accuracy:.2f}%")
print(f"Candidate model: {MODEL_PATH}")
print(f"Candidate class mapping: {CLASSES_PATH}")
print("\nThe existing production model has not been overwritten.")
