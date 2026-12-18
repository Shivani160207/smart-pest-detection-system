
from pathlib import Path
import random
import matplotlib.pyplot as plt
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "IP102"
OUTPUT_DIR = BASE_DIR / "pest_analysis" / "english_grain_aphid_audit"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

TARGET_CLASS = "english grain aphid"

# Read class names
with open(DATASET_DIR / "classes.txt", encoding="utf-8") as f:
    classes = [line.strip() for line in f if line.strip()]

clean_classes = []

for line in classes:
    parts = line.split(maxsplit=1)

    if len(parts) == 2 and parts[0].rstrip(".:").isdigit():
        clean_classes.append(parts[1].strip())
    else:
        clean_classes.append(line)

# Find class ID
class_id = next(
    i for i, name in enumerate(clean_classes)
    if name.lower() == TARGET_CLASS
)

# Read training annotations
files = []

with open(DATASET_DIR / "train.txt", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()

        if len(parts) >= 2 and int(parts[1]) == class_id:
            files.append(parts[0])

print("Class:", TARGET_CLASS)
print("Class ID:", class_id)
print("Total training images:", len(files))

# Shuffle and create contact sheets
random.shuffle(files)

for start in range(0, len(files), 24):
    batch = files[start:start + 24]

    fig, axes = plt.subplots(4, 6, figsize=(16, 12))
    axes = axes.flatten()

    for ax, filename in zip(axes, batch):
        image_path = DATASET_DIR / "images" / filename

        try:
            with Image.open(image_path) as img:
                ax.imshow(img.convert("RGB"))

            ax.set_title(filename, fontsize=8)

        except Exception as e:
            ax.text(0.5, 0.5, "Image unavailable",
                    ha="center", va="center")

        ax.axis("off")

    for ax in axes[len(batch):]:
        ax.axis("off")

    fig.suptitle(
        f"English Grain Aphid: images {start + 1} to {start + len(batch)}",
        fontsize=14
    )

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / f"aphid_{start // 24 + 1}.png",
        dpi=130
    )

    plt.close()

print("\nContact sheets saved:", OUTPUT_DIR)
