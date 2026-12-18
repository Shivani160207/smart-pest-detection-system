
from pathlib import Path
import csv
import hashlib
import shutil
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "IP102"
IMAGE_DIR = DATASET_DIR / "images"
AUDIT_CSV = BASE_DIR / "beet_fly_manual_audit.csv"

OUT_DIR = BASE_DIR / "dataset" / "IP102_beet_fly_experiment"
OUT_IMAGES = OUT_DIR / "images"

# Remove the previous experimental output only.
if OUT_DIR.exists():
    shutil.rmtree(OUT_DIR)

OUT_IMAGES.mkdir(parents=True, exist_ok=True)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def dhash(path, hash_size=8):
    with Image.open(path) as im:
        im = im.convert("L").resize((hash_size + 1, hash_size))
        pixels = list(im.get_flattened_data())

    bits = []
    for row in range(hash_size):
        start = row * (hash_size + 1)
        for col in range(hash_size):
            bits.append(
                pixels[start + col] > pixels[start + col + 1]
            )

    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)

    return value

def hamming(a, b):
    return (a ^ b).bit_count()

# Read audit
with open(AUDIT_CSV, newline="", encoding="utf-8-sig") as f:
    audit = list(csv.DictReader(f))

# Read original training annotations
train_labels = {}

with open(DATASET_DIR / "train.txt", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 2:
            train_labels[parts[0]] = int(parts[1])

records = []
missing = []

for row in audit:
    filename = row["filename"].strip()
    decision = row["decision"].strip().lower()
    image_path = IMAGE_DIR / filename

    if not image_path.exists():
        missing.append(filename)
        continue

    records.append({
        "filename": filename,
        "decision": decision,
        "path": image_path,
        "sha256": sha256(image_path),
        "dhash": dhash(image_path)
    })

# Duplicate report
duplicates = []

for i in range(len(records)):
    for j in range(i + 1, len(records)):
        a = records[i]
        b = records[j]

        if a["sha256"] == b["sha256"]:
            duplicates.append(
                [a["filename"], b["filename"], "exact", 0]
            )
        else:
            distance = hamming(a["dhash"], b["dhash"])

            if distance <= 6:
                duplicates.append([
                    a["filename"],
                    b["filename"],
                    "near-duplicate candidate",
                    distance
                ])

with open(
    OUT_DIR / "duplicate_candidates.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:
    writer = csv.writer(f)
    writer.writerow([
        "filename_1",
        "filename_2",
        "match_type",
        "dhash_distance"
    ])
    writer.writerows(duplicates)

# Copy only keep images
copied = []

for record in records:
    if record["decision"] != "keep":
        continue

    filename = record["filename"]

    if filename not in train_labels:
        print("WARNING: No training label:", filename)
        continue

    shutil.copy2(
        record["path"],
        OUT_IMAGES / filename
    )

    copied.append((filename, train_labels[filename]))

# Save annotations
with open(OUT_DIR / "train.txt", "w", encoding="utf-8") as f:
    for filename, label in copied:
        f.write(f"{filename} {label}\n")

print("\n========== UPDATED EXPERIMENTAL DATASET ==========")
print("Audit rows:", len(audit))
print("Images found:", len(records))
print("Missing images:", len(missing))
print("Images copied:", len(copied))
print("Duplicate candidate pairs:", len(duplicates))
print("Output folder:", OUT_DIR)

print("\nDecision counts:")
for decision in ["keep", "review", "exclude_candidate"]:
    count = sum(
        r["decision"] == decision for r in records
    )
    print(f"{decision}: {count}")

print("\nOriginal IP102 dataset was not modified.")
