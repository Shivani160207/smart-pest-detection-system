from pathlib import Path
from predict_disease import predict_disease_top3, predict_disease

# Validation dataset folder
val_dir = Path("dataset/PlantVillage/val")

# Find the first available image
image_extensions = {".jpg", ".jpeg", ".png", ".bmp"}

image_path = next(
    (
        file for file in val_dir.rglob("*")
        if file.is_file() and file.suffix.lower() in image_extensions
    ),
    None
)

# Check whether an image was found
if image_path is None:
    raise FileNotFoundError(
        "No images found. Please check dataset/PlantVillage/val."
    )

print("Testing image:", image_path)

# Test Top-3 predictions
results = predict_disease_top3(
    str(image_path),
    top_k=3
)

print("\nTop 3 Disease Predictions:")
for i, result in enumerate(results, start=1):
    print(
        f"{i}. {result['prediction']} "
        f"- {result['confidence']}%"
    )

# Test backward compatibility
print("\nOriginal Prediction Function:")
print(predict_disease(str(image_path)))