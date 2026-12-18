
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "IP102"
OUTPUT_DIR = BASE_DIR / "pest_analysis"

# Read class mapping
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

# Collect beet fly training images
filenames = []

with open(DATASET_DIR / "train.txt", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 2 and int(parts[1]) == class_id:
            filenames.append(parts[0])

# Create manual review sheet
audit = pd.DataFrame({
    "filename": filenames,
    "decision": ["review"] * len(filenames),
    "reason": [""] * len(filenames)
})

output = OUTPUT_DIR / "beet_fly_manual_audit.csv"
audit.to_csv(output, index=False)

print("Audit file created:", output)
print("Total images:", len(audit))
print(audit.head())
