
from pathlib import Path
from collections import defaultdict, Counter
import re
import csv

ROOT = Path("dataset/New Plant Diseases Dataset(Augmented)")

TRAIN_DIR = ROOT / "train"
VALID_DIR = ROOT / "valid"

# Augmentation suffixes commonly found in these filenames
AUGMENTATION_PATTERN = re.compile(
    r"_(?:90deg|180deg|270deg|new.*|Flip.*|flip.*)$",
    re.IGNORECASE
)

def get_image_info(path):
    stem = path.stem

    # UUID is the part before ___
    if "___" not in stem:
        return None

    source_id = stem.split("___", 1)[0]
    class_name = path.parent.name

    remainder = stem.split("___", 1)[1]

    is_augmented = bool(
        AUGMENTATION_PATTERN.search(remainder)
    )

    return class_name, source_id, is_augmented


def scan_folder(folder):
    groups = defaultdict(list)
    total = 0
    missing_uuid = []

    for path in folder.rglob("*"):
        if not path.is_file():
            continue

        if path.suffix.lower() not in [".jpg", ".jpeg", ".png"]:
            continue

        total += 1
        info = get_image_info(path)

        if info is None:
            missing_uuid.append(str(path))
            continue

        class_name, source_id, augmented = info
        groups[(class_name, source_id)].append(
            (path, augmented)
        )

    return groups, total, missing_uuid


train_groups, train_total, train_missing = scan_folder(TRAIN_DIR)
valid_groups, valid_total, valid_missing = scan_folder(VALID_DIR)

train_ids = set(train_groups)
valid_ids = set(valid_groups)

shared_ids = train_ids.intersection(valid_ids)

print("\n========== DATASET AUDIT ==========")

print("\nTRAIN")
print("Total images:", train_total)
print("Unique source groups:", len(train_groups))
print("Missing UUID filenames:", len(train_missing))

print("\nVALIDATION")
print("Total images:", valid_total)
print("Unique source groups:", len(valid_groups))
print("Missing UUID filenames:", len(valid_missing))

print("\nSOURCE GROUP OVERLAP")
print("Shared class + UUID groups:", len(shared_ids))

print("\nSHARED GROUP EXAMPLES")

for key in list(sorted(shared_ids))[:15]:
    print(key)

print("\nAUGMENTATION COUNTS")

for name, groups in [
    ("TRAIN", train_groups),
    ("VALIDATION", valid_groups)
]:
    original = sum(
        1 for items in groups.values()
        for _, augmented in items if not augmented
    )

    augmented = sum(
        1 for items in groups.values()
        for _, is_augmented in items if is_augmented
    )

    print(f"\n{name}")
    print("Original-looking images:", original)
    print("Augmented images:", augmented)

# Save audit details without modifying the dataset
with open(
    "dataset_group_audit.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.writer(f)
    writer.writerow([
        "Class",
        "Source UUID",
        "Train image count",
        "Validation image count"
    ])

    for key in sorted(train_ids | valid_ids):
        writer.writerow([
            key[0],
            key[1],
            len(train_groups.get(key, [])),
            len(valid_groups.get(key, []))
        ])

print("\nSaved: dataset_group_audit.csv")
print("==================================")
