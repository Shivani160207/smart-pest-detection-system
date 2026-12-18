
import json
import shutil
from pathlib import Path
from datetime import date

BASE_DIR = Path(__file__).resolve().parent

FILE_PATH = BASE_DIR / "data" / "pest_recommendations.json"

BACKUP_PATH = (
    BASE_DIR / "data" /
    "pest_recommendations_before_rice_leaf_roller.json"
)

PEST_NAME = "rice leaf roller"

# Load database
with open(FILE_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if PEST_NAME not in data:
    raise ValueError(f"{PEST_NAME} not found in database.")

record = data[PEST_NAME]

if record.get("status") != "verified":
    raise ValueError("Rice leaf roller is not marked as verified.")

# Create backup before modification
shutil.copy2(FILE_PATH, BACKUP_PATH)

# Treatment timeline
record["treatment_plan"] = {

    "immediate_action": [
        "Inspect rice leaves for longitudinal folding and white feeding marks.",
        "Open a few folded leaves carefully and check for active larvae.",
        "Record the number of freshly damaged leaves containing larvae per hill.",
        "Avoid spraying pesticides based only on the image prediction."
    ],

    "short_term_action": [
        "Clip and remove severely affected leaves where practical.",
        "Keep field bunds clean and remove grassy weeds.",
        "Avoid excessive nitrogen fertilizer.",
        "Conserve beneficial insects and natural enemies.",
        "Consider Trichogramma chilonis biological control through a local agricultural extension recommendation.",
        "Neem-based options such as NSKE or registered azadirachtin formulations may be considered under locally approved guidance."
    ],

    "long_term_action": [
        "Monitor the crop regularly throughout the growing season.",
        "Maintain balanced fertilizer application.",
        "Use locally recommended resistant rice varieties where available.",
        "Conserve natural enemies and follow integrated pest management practices.",
        "Review pest levels before deciding on further intervention."
    ]
}

# Preserve existing management categories and add
# a clearly separated organic management category.
management = record.setdefault("management", {})

management["organic"] = [
    "Neem seed kernel extract (NSKE) 5% is listed in TNAU organic rice pest management guidance.",
    "Neem oil and registered azadirachtin-based options are included in TNAU organic management guidance.",
    "Use botanical preparations only according to locally applicable recommendations and product instructions."
]

# Keep biological control options
management["biological"] = [
    "Conserve natural enemies in the field.",
    "Trichogramma parasitoids are included in rice IPM guidance.",
    "Trichogramma chilonis is listed by TNAU for rice leaf folder management."
]

# Chemical guidance remains cautious.
# No product or dosage is recommended without current
# crop-pest registration and label verification.
management["chemical"] = [
    "Consider chemical intervention only when the locally applicable economic threshold is crossed.",
    "Confirm the pest identification and infestation level before treatment.",
    "Use only a currently registered product whose approved label specifically covers rice leaf folder.",
    "Follow the approved label, waiting period, protective equipment requirements and local agricultural extension advice.",
    "Do not select or mix pesticides based only on model confidence."
]

# Inspection schedule
record["inspection_schedule"] = [
    {
        "stage": "Initial inspection",
        "action": "Inspect leaves for fresh folds, feeding damage and active larvae."
    },
    {
        "stage": "Follow-up inspection",
        "action": "Recheck damaged hills and record the number of fully damaged leaves containing larvae."
    },
    {
        "stage": "After management",
        "action": "Check for new leaf damage and active larvae before considering further intervention."
    }
]

# Severity guidance based on NIPHM rice IPM thresholds
record["severity_guidance"] = [
    {
        "crop_stage": "Early to late tillering",
        "threshold": "2 fully damaged leaves with larvae per hill",
        "source": "NIPHM Integrated Pest Management Package for Rice"
    },
    {
        "crop_stage": "Panicle initiation to booting",
        "threshold": "2 fully damaged leaves per hill",
        "source": "NIPHM Integrated Pest Management Package for Rice"
    }
]

# No unverified product prices or chemical products are added.
record["products"] = []

record["estimated_cost"] = {
    "minimum": None,
    "maximum": None,
    "currency": "INR",
    "note": "Cost estimation pending verified local product and application prices."
}

record["last_verified"] = date.today().isoformat()

# Save updated database
with open(FILE_PATH, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=4, ensure_ascii=False)

# Verify saved record
with open(FILE_PATH, "r", encoding="utf-8") as file:
    saved_data = json.load(file)

updated = saved_data[PEST_NAME]

assert updated["treatment_plan"]["immediate_action"]
assert updated["treatment_plan"]["short_term_action"]
assert updated["treatment_plan"]["long_term_action"]
assert updated["management"]["organic"]
assert updated["management"]["biological"]
assert updated["management"]["chemical"]
assert updated["inspection_schedule"]
assert updated["severity_guidance"]

print("\nRice Leaf Roller treatment plan updated successfully!")

print("Status:", updated["status"])
print("Crop:", updated["affected_crops"])
print("Immediate actions:", len(updated["treatment_plan"]["immediate_action"]))
print("Short-term actions:", len(updated["treatment_plan"]["short_term_action"]))
print("Long-term actions:", len(updated["treatment_plan"]["long_term_action"]))
print("Organic options:", len(updated["management"]["organic"]))
print("Biological options:", len(updated["management"]["biological"]))
print("Chemical guidance:", len(updated["management"]["chemical"]))
print("Inspection stages:", len(updated["inspection_schedule"]))
print("Severity thresholds:", len(updated["severity_guidance"]))
print("Backup:", BACKUP_PATH.name)
print("Total pest records:", len(saved_data))
