
from pathlib import Path
import random
import matplotlib.pyplot as plt
from PIL import Image
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "IP102"
OUTPUT_DIR = BASE_DIR / "pest_analysis" / "training_samples"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

TARGET_CLASSES = [
    "Polyphagotars onemus latus",
    "beet fly",
    "english grain aphid",
    "large cutworm",
    "therioaphis maculata Buckton"
]

with open(DATASET_DIR / "classes.txt", encoding="utf-8") as f:
    classes = [line.strip() for line in f if line.strip()]

clean_classes = []
for line in classes:
    parts = line.split(maxsplit=1)
    if len(parts) == 2 and parts[0].rstrip(".:").isdigit():
        clean_classes.append(parts[1].strip())
    else:
        clean_classes.append(line)

class_to_id = {
    name.lower(): idx for idx, name in enumerate(clean_classes)
}

annotations = {}

with open(DATASET_DIR / "train.txt", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 2:
            filename = parts[0]
            label = int(parts[1])
            annotations.setdefault(label, []).append(filename)

for class_name in TARGET_CLASSES:
    class_id = class_to_id.get(class_name.lower())

    if class_id is None:
        print("Class not found:", class_name)
        continue

    samples = annotations.get(class_id, [])
    selected = random.sample(samples, min(12, len(samples)))

    fig, axes = plt.subplots(3, 4, figsize=(14, 10))
    axes = axes.flatten()

    for ax, filename in zip(axes, selected):
        image_path = DATASET_DIR / "images" / filename

        try:
            with Image.open(image_path) as img:
                ax.imshow(img.convert("RGB"))
            ax.set_title(filename, fontsize=8)
        except Exception:
            ax.text(0.5, 0.5, "Image unavailable",
                    ha="center", va="center")

        ax.axis("off")

    for ax in axes[len(selected):]:
        ax.axis("off")

    fig.suptitle(
        f"Training samples: {class_name} ({len(samples)} images)",
        fontsize=14
    )

    plt.tight_layout()
    safe_name = "".join(
        c if c.isalnum() else "_"
        for c in class_name
    )

    plt.savefig(
        OUTPUT_DIR / f"{safe_name}.png",
        dpi=130
    )
    plt.close()

print("Training sample galleries saved:", OUTPUT_DIR)
