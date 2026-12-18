
from pathlib import Path
import matplotlib.pyplot as plt
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "IP102"
OUTPUT_DIR = BASE_DIR / "pest_analysis" / "beet_fly_full_audit"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Find beet fly class ID
with open(DATASET_DIR / "classes.txt", encoding="utf-8") as f:
    classes = [line.strip() for line in f if line.strip()]

clean_classes = []
for line in classes:
    parts = line.split(maxsplit=1)
    if len(parts) == 2 and parts[0].rstrip(".:").isdigit():
        clean_classes.append(parts[1].strip())
    else:
        clean_classes.append(line)

class_id = next(
    i for i, name in enumerate(clean_classes)
    if name.lower() == "beet fly"
)

# Collect every beet fly training image
files = []

with open(DATASET_DIR / "train.txt", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 2 and int(parts[1]) == class_id:
            files.append(parts[0])

print("Total beet fly images:", len(files))

# Generate contact sheets of 12 images each
for start in range(0, len(files), 12):
    batch = files[start:start + 12]

    fig, axes = plt.subplots(3, 4, figsize=(14, 10))
    axes = axes.flatten()

    for ax, filename in zip(axes, batch):
        path = DATASET_DIR / "images" / filename

        try:
            with Image.open(path) as img:
                ax.imshow(img.convert("RGB"))
            ax.set_title(filename, fontsize=9)
        except Exception:
            ax.text(0.5, 0.5, "Cannot open image",
                    ha="center", va="center")

        ax.axis("off")

    for ax in axes[len(batch):]:
        ax.axis("off")

    fig.suptitle(
        f"Beet fly audit: images {start + 1} to {start + len(batch)}",
        fontsize=14
    )

    plt.tight_layout()
    plt.savefig(
        OUTPUT_DIR / f"beet_fly_{start // 12 + 1}.png",
        dpi=130
    )
    plt.close()

print("Full audit saved:", OUTPUT_DIR)
