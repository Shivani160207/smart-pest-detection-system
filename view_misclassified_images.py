
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
from pathlib import Path
import math

CSV_PATH = Path(
    "plantvillage_analysis/incorrect_predictions.csv"
)

df = pd.read_csv(CSV_PATH)

# Focus on the most common confusion pairs
pairs = [
    ("Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
     "Corn_(maize)___Northern_Leaf_Blight"),

    ("Tomato___Late_blight",
     "Tomato___Early_blight"),

    ("Tomato___Spider_mites Two-spotted_spider_mite",
     "Tomato___Target_Spot"),

    ("Grape___Esca_(Black_Measles)",
     "Grape___Black_rot")
]

OUTPUT_DIR = Path("plantvillage_analysis/galleries")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for index, (actual, predicted) in enumerate(pairs, 1):

    selected = df[
        (df["Actual Class"] == actual) &
        (df["Predicted Class"] == predicted)
    ]

    if selected.empty:
        continue

    # Show up to 6 examples per confusion pair
    selected = selected.head(6)

    cols = 3
    rows = math.ceil(len(selected) / cols)

    fig, axes = plt.subplots(
        rows, cols,
        figsize=(15, 5 * rows)
    )

    axes = axes.flatten() if hasattr(axes, "flatten") else [axes]

    for ax, (_, record) in zip(axes, selected.iterrows()):

        image = Image.open(record["Image"]).convert("RGB")

        ax.imshow(image)
        ax.set_title(
            f"Actual: {actual.split('___')[-1]}\n"
            f"Predicted: {predicted.split('___')[-1]}\n"
            f"Confidence: {record['Confidence (%)']}%",
            fontsize=8
        )
        ax.axis("off")

    for ax in axes[len(selected):]:
        ax.axis("off")

    fig.suptitle(
        f"Confusion Pair {index}",
        fontsize=14
    )

    plt.tight_layout()

    output_path = OUTPUT_DIR / f"confusion_pair_{index}.png"

    plt.savefig(output_path, dpi=150)
    plt.close()

    print("Saved:", output_path)

print("\nAll galleries generated!")
