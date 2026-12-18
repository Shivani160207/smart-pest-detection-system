
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CLASS_FILE = BASE_DIR / "models" / "pest_classes.json"
OUTPUT_DIR = BASE_DIR / "data"
OUTPUT_FILE = OUTPUT_DIR / "pest_recommendations.json"

# Load the exact class names used by the trained model.
with open(CLASS_FILE, "r", encoding="utf-8") as file:
    pest_classes = json.load(file)

recommendations = {}

for pest in pest_classes:

    recommendations[pest] = {
        "status": "needs_research",
        "common_name": pest,
        "symptoms": [],
        "affected_crops": [],
        "damage": "",
        "management": {
            "cultural": [],
            "biological": [],
            "chemical": []
        },
        "prevention": [],
        "follow_up": "",
        "sources": []
    }

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    json.dump(
        recommendations,
        file,
        indent=4,
        ensure_ascii=False
    )

print("Pest recommendation template created successfully!")
print("Total pest classes:", len(recommendations))
print("Output:", OUTPUT_FILE)
