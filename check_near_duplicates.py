
from pathlib import Path
from PIL import Image
import imagehash
from collections import defaultdict
import csv
import time

TRAIN_DIR = Path(
    "dataset/New Plant Diseases Dataset(Augmented)/train"
)

VAL_DIR = Path(
    "dataset/New Plant Diseases Dataset(Augmented)/valid"
)

OUTPUT = Path("near_duplicate_results.csv")

EXTENSIONS = {".jpg", ".jpeg", ".png"}
THRESHOLD = 5


# BK-tree implementation
class BKTree:

    def __init__(self):
        self.root = None

    def distance(self, a, b):
        return (a - b)

    def add(self, item):
        if self.root is None:
            self.root = [item, {}]
            return

        node = self.root

        while True:
            d = self.distance(item[0], node[0][0])

            if d not in node[1]:
                node[1][d] = [item, {}]
                return

            node = node[1][d]

    def search(self, target, threshold):
        results = []

        if self.root is None:
            return results

        stack = [self.root]

        while stack:
            node = stack.pop()

            d = self.distance(target, node[0][0])

            if d <= threshold:
                results.append((d, node[0][1]))

            low = d - threshold
            high = d + threshold

            for edge, child in node[1].items():
                if low <= edge <= high:
                    stack.append(child)

        return results


start = time.time()

print("Building BK-tree from training images...")

tree = BKTree()
train_count = 0

for path in TRAIN_DIR.rglob("*"):

    if path.suffix.lower() not in EXTENSIONS:
        continue

    try:
        with Image.open(path) as img:
            h = imagehash.phash(img.convert("RGB"))

        tree.add((h, str(path)))
        train_count += 1

    except Exception:
        continue

    if train_count % 5000 == 0:
        print("Training images indexed:", train_count)

print("Training images indexed:", train_count)

print("\nChecking validation images...")

matches = []
val_count = 0

for path in VAL_DIR.rglob("*"):

    if path.suffix.lower() not in EXTENSIONS:
        continue

    try:
        with Image.open(path) as img:
            h = imagehash.phash(img.convert("RGB"))

        results = tree.search(h, THRESHOLD)

        for distance, train_path in results:
            matches.append([
                distance,
                str(path),
                train_path
            ])

        val_count += 1

    except Exception:
        continue

    if val_count % 1000 == 0:
        print("Validation images checked:", val_count)

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "hash_distance",
        "validation_image",
        "training_image"
    ])
    writer.writerows(matches)

print("\n========== RESULTS ==========")
print("Training images:", train_count)
print("Validation images:", val_count)
print("Potential matches:", len(matches))
print("Saved to:", OUTPUT)
print("Elapsed time:", round(time.time() - start, 2), "seconds")
