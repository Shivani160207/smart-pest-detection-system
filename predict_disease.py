
import json
from pathlib import Path

import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# ==========================================
# 2. LOAD DISEASE CLASS NAMES
# ==========================================

class_file = MODEL_DIR / "disease_classes.json"

if not class_file.exists():
    raise FileNotFoundError(
        f"Disease class file not found: {class_file}"
    )

with open(
    class_file,
    "r",
    encoding="utf-8"
) as file:
    class_names = json.load(file)


# ==========================================
# 3. LOAD TRAINED RESNET18 MODEL
# ==========================================

model = models.resnet18(weights=None)

model.fc = nn.Linear(
    model.fc.in_features,
    len(class_names)
)

model_path = MODEL_DIR / "plant_disease_resnet18.pth"

if not model_path.exists():
    raise FileNotFoundError(
        f"Trained model not found: {model_path}"
    )

model.load_state_dict(
    torch.load(
        model_path,
        map_location=device,
        weights_only=True
    )
)

model.to(device)
model.eval()


# ==========================================
# 4. IMAGE PREPROCESSING
# ==========================================

preprocess = transforms.Compose([

    transforms.Resize((224, 224)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )

])


# ==========================================
# 5. TOP-K DISEASE PREDICTIONS
# ==========================================

def predict_disease_top3(image_path, top_k=3):

    """
    Returns the top K predicted plant diseases.

    Each result contains:
        prediction: Disease class name
        confidence: Model score in percentage

    These scores are softmax outputs, not calibrated
    probabilities.
    """

    if not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")

    top_k = min(top_k, len(class_names))

    with Image.open(image_path) as image:

        image = image.convert("RGB")

        tensor = preprocess(image).unsqueeze(0).to(device)

    with torch.no_grad():

        outputs = model(tensor)

        probabilities = torch.softmax(
            outputs,
            dim=1
        )[0]

    top_scores, top_indices = torch.topk(
        probabilities,
        k=top_k
    )

    predictions = []

    for score, index in zip(top_scores, top_indices):

        predictions.append({

            "prediction": class_names[index.item()],

            "confidence": round(
                score.item() * 100,
                2
            )

        })

    return predictions


# ==========================================
# 6. BACKWARD-COMPATIBLE PREDICTION FUNCTION
# ==========================================

def predict_disease(image_path):

    """
    Preserves the original function format.

    Existing Flask code can continue using:

        result = predict_disease(image_path)

        result["prediction"]
        result["confidence"]
    """

    predictions = predict_disease_top3(
        image_path,
        top_k=1
    )

    return {

        "prediction": predictions[0]["prediction"],

        "confidence": predictions[0]["confidence"]

    }
