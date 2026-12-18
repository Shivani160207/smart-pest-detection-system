
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "dataset" / "IP102"
IMAGE_DIR = DATA_DIR / "images"

SPLITS = ["train", "val", "test"]


def load_classes():
    class_file = DATA_DIR / "classes.txt"

    if not class_file.exists():
        raise FileNotFoundError("classes.txt is missing!")

    classes = {}

    for line in class_file.read_text(
        encoding="utf-8"
    ).splitlines():

        parts = line.strip().split(maxsplit=1)

        if len(parts) != 2:
            continue

        original_id = int(parts[0])
        pest_name = parts[1].strip()

        # Official IDs are 1-102.
        # Model labels are 0-101.
        classes[original_id - 1] = pest_name

    return classes


def verify_split(split_name, classes):
    annotation_file = DATA_DIR / f"{split_name}.txt"

    if not annotation_file.exists():
        raise FileNotFoundError(annotation_file)

    counts = Counter()
    missing_images = []
    total = 0

    with annotation_file.open(
        "r", encoding="utf-8"
    ) as file:

        for line in file:
            parts = line.strip().split()

            if len(parts) != 2:
                continue

            filename = parts[0]
            label = int(parts[1])

            total += 1
            counts[label] += 1

            if label not in classes:
                raise ValueError(
                    f"Unknown label {label} in {split_name}"
                )

            if not (IMAGE_DIR / filename).is_file():
                missing_images.append(filename)

    print(f"\n{split_name.upper()} DATASET")
    print("-" * 40)
    print("Total annotations:", total)
    print("Classes found:", len(counts))
    print("Missing images:", len(missing_images))

    if missing_images:
        print("Examples:", missing_images[:5])

    print("Top 5 classes:")

    for label, count in counts.most_common(5):
        print(classes[label], ":", count)

    return total, counts, missing_images


def main():
    print("IP102 DATASET VERIFICATION")

    classes = load_classes()

    print("Total pest classes:", len(classes))

    if len(classes) != 102:
        raise ValueError("Expected exactly 102 classes!")

    results = {}

    for split in SPLITS:
        results[split] = verify_split(split, classes)

    print("\nVERIFICATION SUMMARY")
    print("=" * 40)

    for split, result in results.items():
        total, counts, missing = result

        print(
            f"{split}: {total} images | "
            f"{len(counts)} classes | "
            f"{len(missing)} missing"
        )

    print("\nVerification completed.")


if __name__ == "__main__":
    main()
