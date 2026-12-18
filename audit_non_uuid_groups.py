
from pathlib import Path
from collections import defaultdict
import re
import csv

ROOT = Path("dataset/New Plant Diseases Dataset(Augmented)")

TRAIN_DIR = ROOT / "train"
VALID_DIR = ROOT / "valid"

UUID_PATTERN = re.compile(
    r"^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{12})___(.*)$"
)

AUGMENTATION_SUFFIX = re.compile(
    r"(?:_flipLR|_flipUD|_90deg|_180deg|_270deg|"
    r"_new.*)$",
    re.IGNORECASE
)


def get_source_key(path):
    stem = path.stem

    match = UUID_PATTERN.match(stem)

    if match:
        return ("UUID", match.group(1))

    # Remove known augmentation suffixes
    base = AUGMENTATION_SUFFIX.sub("", stem)

    if base != stem:
        return ("FILENAME", base)

    return ("FILENAME", stem)


def scan(folder):
    groups = defaultdict(list)

    for path in folder.rglob("*"):
        if not path.is_file():
            continue

        if path.suffix.lower() not in [".jpg", ".jpeg", ".png"]:
            continue

        source_key = get_source_key(path)

        groups[(path.parent.name, source_key)].append(path)

    return groups


train_groups = scan(TRAIN_DIR)
valid_groups = scan(VALID_DIR)

shared = set(train_groups).intersection(valid_groups)

uuid_shared = [
    key for key in shared if key[1][0] == "UUID"
]

filename_shared = [
    key for key in shared if key[1][0] == "FILENAME"
]

print("\n========== IMPROVED GROUP AUDIT ==========")

print("Training source groups:", len(train_groups))
print("Validation source groups:", len(valid_groups))

print("\nShared UUID groups:", len(uuid_shared))
print("Shared non-UUID filename groups:", len(filename_shared))
print("Total shared groups:", len(shared))

print("\nNON-UUID OVERLAP EXAMPLES")

for key in sorted(filename_shared)[:30]:
    print("\nClass:", key[0])
    print("Source:", key[1][1])

    print("Train files:")
    for p in train_groups[key]:
        print(" ", p.name)

    print("Validation files:")
    for p in valid_groups[key]:
        print(" ", p.name)

# Save all overlaps
with open(
    "non_uuid_overlap_report.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.writer(f)

    writer.writerow([
        "Class",
        "Source Type",
        "Source ID",
        "Train Files",
        "Validation Files"
    ])

    for key in sorted(shared):
        writer.writerow([
            key[0],
            key[1][0],
            key[1][1],
            "; ".join(p.name for p in train_groups[key]),
            "; ".join(p.name for p in valid_groups[key])
        ])

print("\nSaved: non_uuid_overlap_report.csv")
print("==========================================")
