
from pathlib import Path
from collections import Counter
from PIL import Image
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "IP102"

# Five classes with the weakest validation performance
TARGET_CLASSES = [
    "therioaphis maculata Buckton",
    "large cutworm",
    "beet fly",
    "Polyphagotars onemus latus",
    "english grain aphid"
]

# Read class names
with open(DATASET_DIR / "classes.txt", "r", encoding="utf-8") as f:
    classes = [line.strip() for line in f if line.strip()]

# Handle files containing numbered class names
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

target_ids = {}
for target in TARGET_CLASSES:
    if target.lower() in class_to_id:
        target_ids[class_to_id[target.lower()]] = target
    else:
        print(f"WARNING: Class not found in classes.txt: {target}")

splits = ["train", "val", "test"]
rows = []

for split in splits:
    annotation_file = DATASET_DIR / f"{split}.txt"
    counts = Counter()
    image_paths = {}

    with open(annotation_file, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue

            filename = parts[0]
            label = int(parts[1])

            if label in target_ids:
                counts[label] += 1
                image_paths.setdefault(label, []).append(filename)

    for class_id, class_name in target_ids.items():
        rows.append({
            "class": class_name,
            "split": split,
            "image_count": counts[class_id]
        })

        # Inspect dimensions of up to 30 images per class
        if split == "train":
            dimensions = []
            for filename in image_paths.get(class_id, [])[:30]:
                path = DATASET_DIR / "images" / filename
                try:
                    with Image.open(path) as img:
                        dimensions.append(img.size)
                except Exception:
                    pass

            if dimensions:
                widths = [w for w, h in dimensions]
                heights = [h for w, h in dimensions]
                print(f"\n{class_name}")
                print(f"  Images inspected: {len(dimensions)}")
                print(f"  Width range: {min(widths)}-{max(widths)}")
                print(f"  Height range: {min(heights)}-{max(heights)}")

# Save report
report = pd.DataFrame(rows)
output = BASE_DIR / "pest_analysis" / "weak_class_dataset_audit.csv"
output.parent.mkdir(exist_ok=True)
report.to_csv(output, index=False)

print("\n========== DATASET AUDIT ==========")
print(report.pivot(
    index="class",
    columns="split",
    values="image_count"
).to_string())

print(f"\nAudit saved to: {output}")
