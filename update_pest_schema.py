
import json
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FILE_PATH = BASE_DIR / "data" / "pest_recommendations.json"
BACKUP_PATH = BASE_DIR / "data" / "pest_recommendations_backup.json"

# Preserve the original database
shutil.copy2(FILE_PATH, BACKUP_PATH)

with open(FILE_PATH, "r", encoding="utf-8") as file:
    recommendations = json.load(file)

if not isinstance(recommendations, dict):
    raise ValueError("Invalid recommendation database format.")

for pest_name, record in recommendations.items():

    record.setdefault("treatment_plan", {
        "immediate_action": [],
        "short_term_action": [],
        "long_term_action": []
    })

    record.setdefault("products", [])

    record.setdefault("estimated_cost", {
        "minimum": None,
        "maximum": None,
        "currency": "INR"
    })

    record.setdefault("inspection_schedule", [])

    record.setdefault("severity_guidance", [])

    record.setdefault("last_verified", None)

with open(FILE_PATH, "w", encoding="utf-8") as file:
    json.dump(recommendations, file, indent=4, ensure_ascii=False)

print("Pest recommendation database updated successfully!")
print("Total pest records:", len(recommendations))
print("Backup created:", BACKUP_PATH.name)
