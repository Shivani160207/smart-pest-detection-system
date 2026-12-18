
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
ANALYSIS_DIR = BASE_DIR / "pest_analysis"
OUTPUT_DIR = ANALYSIS_DIR / "error_galleries"

OUTPUT_DIR.mkdir(exist_ok=True)

errors = pd.read_csv(
    ANALYSIS_DIR / "incorrect_predictions.csv"
)

weakest = [
    "therioaphis maculata Buckton",
    "large cutworm",
    "beet fly",
    "Polyphagotars onemus latus",
    "english grain aphid"
]

for pest in weakest:

    subset = errors[
        errors["actual_pest"] == pest
    ].head(6)

    if subset.empty:
        continue

    fig, axes = plt.subplots(
        2, 3,
        figsize=(13, 8)
    )

    axes = axes.flatten()

    for ax, (_, row) in zip(axes, subset.iterrows()):

        image_path = Path(row["image"])

        with Image.open(image_path) as image:
            ax.imshow(image.convert("RGB"))

        ax.set_title(
            f"Predicted:\n{row['predicted_pest']}",
            fontsize=9
        )

        ax.axis("off")

    for ax in axes[len(subset):]:
        ax.axis("off")

    fig.suptitle(
        f"Actual pest: {pest}",
        fontsize=14
    )

    plt.tight_layout()

    safe_name = "".join(
        c if c.isalnum() else "_"
        for c in pest
    )

    plt.savefig(
        OUTPUT_DIR / f"{safe_name}.png",
        dpi=150
    )

    plt.close()

print("Error galleries saved:", OUTPUT_DIR)
