
import json
import time
from pathlib import Path

import torch
import pandas as pd

from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader

# -------------------------------
# CONFIGURATION
# -------------------------------

DATA_DIR = Path("dataset/PlantVillage/val")
MODEL_PATH = Path("models/plant_disease_resnet18_candidate.pth")
CLASSES_PATH = Path("models/disease_classes_candidate.json")

OUTPUT_DIR = Path("plantvillage_analysis")
OUTPUT_DIR.mkdir(exist_ok=True)

# CPU optimization
torch.set_num_threads(4)

DEVICE = torch.device("cpu")

print("Device:", DEVICE)
print("CPU threads:", torch.get_num_threads())

# -------------------------------
# LOAD CLASSES
# -------------------------------

with open(CLASSES_PATH, "r") as f:
    classes = json.load(f)

# -------------------------------
# TRANSFORM
# -------------------------------

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

# -------------------------------
# DATASET
# -------------------------------

dataset = datasets.ImageFolder(
    root=str(DATA_DIR),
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

print("Total images:", len(dataset))
print("Total batches:", len(loader))

# -------------------------------
# LOAD MODEL
# -------------------------------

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

print("Model loaded successfully!")

# -------------------------------
# FIND INCORRECT PREDICTIONS
# -------------------------------

errors = []
image_index = 0

start_time = time.time()

with torch.inference_mode():

    for batch_idx, (images, labels) in enumerate(loader):

        outputs = model(images)

        probabilities = torch.softmax(outputs, dim=1)

        predictions = outputs.argmax(dim=1)
        confidence = probabilities.max(dim=1).values

        for j in range(len(labels)):

            actual = labels[j].item()
            predicted = predictions[j].item()

            if actual != predicted:

                image_path = dataset.samples[image_index][0]

                errors.append({
                    "Image": image_path,
                    "Actual Class": classes[actual],
                    "Predicted Class": classes[predicted],
                    "Confidence (%)": round(
                        confidence[j].item() * 100, 2
                    )
                })

            image_index += 1

        if (batch_idx + 1) % 25 == 0:
            print(
                f"Processed {batch_idx + 1}/{len(loader)} batches | "
                f"Errors found: {len(errors)}"
            )

# -------------------------------
# SAVE RESULTS
# -------------------------------

df = pd.DataFrame(errors)

output_file = OUTPUT_DIR / "incorrect_predictions.csv"

df.to_csv(output_file, index=False)

print("\n========== ERROR ANALYSIS ==========")

print("Total images:", len(dataset))
print("Incorrect predictions:", len(df))

print("\nTop 20 confusion pairs:")

if not df.empty:

    confusion = (
        df.groupby(["Actual Class", "Predicted Class"])
        .size()
        .sort_values(ascending=False)
        .head(20)
    )

    print(confusion)

else:
    print("No incorrect predictions found.")

print("\nElapsed time:", round((time.time() - start_time) / 60, 2), "minutes")
print("Saved:", output_file)
print("====================================")
