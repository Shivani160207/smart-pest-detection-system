
import os
import hashlib

from pathlib import Path

TRAIN_DIR = Path(
    "dataset/New Plant Diseases Dataset(Augmented)/train"
)

VAL_DIR = Path(
    "dataset/New Plant Diseases Dataset(Augmented)/valid"
)


def get_hash(path):
    sha = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha.update(chunk)

    return sha.hexdigest()


print("Checking training images...")
train_hashes = {}

for path in TRAIN_DIR.rglob("*"):
    if path.suffix.lower() in [".jpg", ".jpeg", ".png"]:
        h = get_hash(path)
        train_hashes.setdefault(h, []).append(str(path))

print("Training images indexed:", len(train_hashes))

print("\nChecking validation images...")

duplicates = []

for path in VAL_DIR.rglob("*"):
    if path.suffix.lower() in [".jpg", ".jpeg", ".png"]:
        h = get_hash(path)

        if h in train_hashes:
            duplicates.append(
                (str(path), train_hashes[h])
            )

print("\n========== DUPLICATE CHECK ==========")
print("Exact duplicate matches:", len(duplicates))

for val_path, train_paths in duplicates[:20]:
    print("\nValidation:", val_path)
    print("Training:", train_paths[0])

print("\nDuplicate check completed.")
