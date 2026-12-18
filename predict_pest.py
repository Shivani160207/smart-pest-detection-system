
from pathlib import Path

import json
import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "pest_resnet18.pth"
CLASSES_PATH = BASE_DIR / "models" / "pest_classes.json"

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# ==================================================
# LOAD MODEL CHECKPOINT
# ==================================================

checkpoint = torch.load(
    MODEL_PATH,
    map_location=DEVICE,
    weights_only=False
)


# ==================================================
# LOAD CLASS NAMES
# ==================================================

with open(CLASSES_PATH, "r", encoding="utf-8") as f:
    classes = json.load(f)


# ==================================================
# VALIDATE MODEL CONFIGURATION
# ==================================================

num_classes = checkpoint["num_classes"]

if len(classes) != num_classes:
    raise ValueError(
        f"Class mismatch: model has {num_classes} outputs, "
        f"but class file has {len(classes)} labels."
    )


# ==================================================
# CREATE RESNET18 MODEL
# ==================================================

model = models.resnet18(weights=None)

model.fc = nn.Linear(
    model.fc.in_features,
    num_classes
)

model.load_state_dict(
    checkpoint["model_state_dict"]
)

model = model.to(DEVICE)
model.eval()


# ==================================================
# IMAGE PREPROCESSING
# ==================================================

image_size = checkpoint.get("image_size", 224)

transform = transforms.Compose([
    transforms.Resize((image_size, image_size)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ==================================================
# TOP-3 PEST PREDICTION
# ==================================================

def predict_pest_top3(image_path, top_k=3):
    """
    Predict the top-k most likely pest classes.

    Returns:
        A list of dictionaries containing:
        - pest_name
        - score

    Note:
        Scores are softmax model scores, not calibrated
        probabilities or guaranteed identification accuracy.
    """

    try:

        # Load image
        with Image.open(image_path) as image:
            image = image.convert("RGB")

            image_tensor = transform(image).unsqueeze(0)

        image_tensor = image_tensor.to(DEVICE)

        # Model prediction
        with torch.inference_mode():

            outputs = model(image_tensor)

            probabilities = torch.softmax(
                outputs,
                dim=1
            )

            top_k = max(
                1,
                min(int(top_k), len(classes))
            )

            top_scores, top_indices = torch.topk(
                probabilities,
                k=top_k,
                dim=1
            )

        # Convert predictions into readable output
        predictions = []

        for score, index in zip(
            top_scores[0],
            top_indices[0]
        ):

            pest_name = classes[index.item()]

            score_percentage = score.item() * 100

            predictions.append({

                "pest_name": pest_name,

                "score": round(
                    score_percentage,
                    2
                )

            })

        return predictions

    except Exception as e:

        raise RuntimeError(
            f"Top pest prediction failed: {e}"
        ) from e


# ==================================================
# BACKWARD-COMPATIBLE SINGLE PREDICTION
# ==================================================

def predict_pest(image_path):
    """
    Existing single-prediction function.

    Preserves compatibility with the current Flask app.

    Returns:
        pest_name, score_percentage
    """

    predictions = predict_pest_top3(
        image_path,
        top_k=1
    )

    pest_name = predictions[0]["pest_name"]

    score = predictions[0]["score"]

    return pest_name, score


# ==================================================
# MAIN TESTING
# ==================================================

if __name__ == "__main__":

    print("Pest model loaded successfully!")

    print("Device:", DEVICE)

    print("Number of classes:", len(classes))

    print("Input image size:", image_size)

    test_image = input(
        "\nEnter the image path for testing: "
    ).strip().strip('"')

    if Path(test_image).is_file():

        predictions = predict_pest_top3(
            test_image,
            top_k=3
        )

        print("\n========== TOP 3 PEST PREDICTIONS ==========")

        for rank, prediction in enumerate(
            predictions,
            start=1
        ):

            print(
                f"{rank}. {prediction['pest_name']}"
            )

            print(
                f"   Model score: {prediction['score']}%"
            )

        print("\n============================================")

    else:

        print(
            "Image file not found:",
            test_image
        )
