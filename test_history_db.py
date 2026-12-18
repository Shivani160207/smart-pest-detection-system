
from history_db import (
    init_db,
    save_prediction,
    get_all_predictions,
    get_prediction_by_id
)


# Initialize database
init_db()


# Insert sample prediction
prediction_id = save_prediction(

    prediction_type="Disease",

    predicted_label="Apple Scab",

    confidence=95.50,

    crop="Apple",

    image_filename="test_image.jpg",

    top_predictions=[
        {
            "prediction": "Apple Scab",
            "confidence": 95.50
        },
        {
            "prediction": "Peach Bacterial Spot",
            "confidence": 3.52
        },
        {
            "prediction": "Apple Healthy",
            "confidence": 0.93
        }
    ]

)

print("\nSample prediction saved.")

# Retrieve all predictions
history = get_all_predictions()

print("\nPrediction History:")

for item in history:
    print(item)


# Retrieve one prediction
single_prediction = get_prediction_by_id(
    prediction_id
)

print("\nSingle Prediction:")

print(single_prediction)
