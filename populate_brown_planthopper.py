
import json
import shutil
from pathlib import Path
from datetime import date, datetime

# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "pest_recommendations.json"

BACKUP_PATH = BASE_DIR / (
    f"pest_recommendations_before_bph_{datetime.now():%Y%m%d_%H%M%S}.json"
)

PEST_NAME = "brown plant hopper"

# --------------------------------------------------
# CHECK DATABASE
# --------------------------------------------------

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Recommendation database not found: {DATA_PATH}"
    )

with open(DATA_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if PEST_NAME not in data:
    raise KeyError(
        f"{PEST_NAME} was not found in the recommendation database."
    )

# --------------------------------------------------
# CREATE BACKUP
# --------------------------------------------------

shutil.copy2(DATA_PATH, BACKUP_PATH)

# --------------------------------------------------
# UPDATE EXISTING RECORD
# Preserve existing fields and add new information.
# --------------------------------------------------

recommendation = data[PEST_NAME]

recommendation["status"] = "verified"
recommendation["common_name"] = "Brown Plant Hopper (BPH)"
recommendation["scientific_name"] = "Nilaparvata lugens"

recommendation["symptoms"] = [
    "Nymphs and adult hoppers gather near the base of rice plants.",
    "Yellowing patches appear in the field.",
    "Affected plants gradually turn brown and dry.",
    "Severely affected plants show a scorched appearance called hopper burn.",
    "Circular patches of drying and lodging may appear in the field.",
    "The pest can transmit grassy stunt and ragged stunt virus diseases."
]

recommendation["affected_crops"] = ["Rice"]

recommendation["damage"] = (
    "Brown plant hopper nymphs and adults suck sap from the base "
    "of rice tillers. Heavy infestation causes yellowing, drying "
    "and hopper burn. Severe infestation can affect plant growth "
    "and grain production."
)

# --------------------------------------------------
# MANAGEMENT METHODS
# --------------------------------------------------

recommendation["management"] = {

    "cultural": [
        "Avoid close planting and maintain locally recommended plant spacing.",
        "Avoid excessive nitrogen fertilization. Apply nitrogen in balanced and split doses.",
        "Use intermittent drainage where appropriate and avoid continuous excessive standing water.",
        "Synchronize planting within the recommended local planting window.",
        "Maintain a suitable rice-free period between crops where locally recommended.",
        "Use locally recommended brown plant hopper-resistant rice varieties.",
        "Install light traps for monitoring pest activity."
    ],

    "biological": [
        "Conserve natural predators such as Lycosa pseudoannulata (wolf spider).",
        "Conserve Cyrtorhinus lividipennis, an important predator of brown plant hopper eggs and nymphs.",
        "Protect spiders, mirid bugs, ladybird beetles and other beneficial insects.",
        "Avoid unnecessary broad-spectrum insecticide applications that can destroy natural enemies.",
        "Consult the local agricultural extension office for suitable biological-control options."
    ],

    "organic": [
        "Neem seed kernel extract (NSKE) 5% is listed in agricultural guidance for brown plant hopper management.",
        "Neem oil-based preparations may be considered under locally approved recommendations.",
        "Botanical preparations should be applied according to verified local guidance and product instructions.",
        "Monitor pest population and beneficial insects before deciding on further intervention."
    ],

    "chemical": [
        "Consider chemical intervention only when the locally applicable economic threshold is reached.",
        "Confirm brown plant hopper identification and count the population near the base of rice tillers.",
        "Use only a currently registered insecticide whose approved label specifically covers the pest and rice crop.",
        "Check current CIBRC registration and local agricultural department recommendations before selecting a product.",
        "Follow the approved label for application method, dose, waiting period and protective equipment.",
        "Avoid indiscriminate insecticide use, particularly products known to cause pest resurgence.",
        "Do not select or mix pesticides based only on the AI model prediction or confidence score."
    ]
}

# --------------------------------------------------
# TREATMENT TIMELINE
# --------------------------------------------------

recommendation["treatment_plan"] = {

    "immediate_action": [
        "Inspect the base of rice plants for brown plant hopper nymphs and adults.",
        "Check for yellowing patches and early signs of hopper burn.",
        "Count the number of hoppers on representative hills in different parts of the field.",
        "Observe the presence of spiders and other natural predators.",
        "Record the crop growth stage and infestation level.",
        "Do not apply pesticides based only on the image prediction."
    ],

    "short_term_action": [
        "Review the hopper population against the locally applicable economic threshold.",
        "Avoid excessive nitrogen fertilizer application.",
        "Use intermittent drainage where appropriate for the crop and field conditions.",
        "Maintain suitable spacing and avoid unnecessary dense planting.",
        "Conserve natural predators such as spiders and Cyrtorhinus lividipennis.",
        "Consider botanical or biological options under locally validated agricultural guidance.",
        "Seek agricultural extension advice if hopper numbers continue to increase."
    ],

    "long_term_action": [
        "Use locally recommended resistant or tolerant rice varieties in future seasons.",
        "Follow balanced and split fertilizer application.",
        "Coordinate planting dates with nearby farmers where feasible.",
        "Maintain a suitable rice-free period between cropping seasons where recommended.",
        "Monitor fields regularly throughout the growing season.",
        "Follow integrated pest management practices to reduce the risk of pest resurgence."
    ]
}

# --------------------------------------------------
# INSPECTION SCHEDULE
# --------------------------------------------------

recommendation["inspection_schedule"] = [

    {
        "stage": "Initial inspection",
        "action": (
            "Inspect the base of rice tillers and record hopper numbers, "
            "yellowing and the presence of natural enemies."
        )
    },

    {
        "stage": "Follow-up inspection",
        "action": (
            "Recount hoppers in representative field locations and "
            "check whether infestation is increasing or decreasing."
        )
    },

    {
        "stage": "After management",
        "action": (
            "Inspect the crop again for live hoppers, fresh hopper burn "
            "and recovery of affected plants."
        )
    }
]

# --------------------------------------------------
# SEVERITY AND MONITORING GUIDANCE
# --------------------------------------------------

recommendation["severity_guidance"] = [

    {
        "crop_stage": "Early to late tillering",
        "threshold": "10-15 brown plant hoppers or white-backed plant hoppers per hill",
        "source": "NIPHM Integrated Pest Management Package for Rice",
        "note": (
            "The NIPHM table groups BPH and WBPH. Treat this as a "
            "monitoring reference and confirm the locally applicable threshold."
        )
    },

    {
        "crop_stage": "Panicle initiation to booting",
        "threshold": "15-20 brown plant hoppers or white-backed plant hoppers per hill",
        "source": "NIPHM Integrated Pest Management Package for Rice",
        "note": (
            "The NIPHM table groups BPH and WBPH. Confirm the crop stage, "
            "field conditions and local agricultural advice before intervention."
        )
    }
]

# --------------------------------------------------
# PRODUCT AND COST INFORMATION
# --------------------------------------------------

recommendation["products"] = []

recommendation["estimated_cost"] = {
    "minimum": None,
    "maximum": None,
    "currency": "INR",
    "note": (
        "Cost estimation pending verification of currently registered "
        "products and local application prices."
    )
}

# --------------------------------------------------
# PREVENTION
# --------------------------------------------------

recommendation["prevention"] = [
    "Avoid excessive nitrogen fertilizer application.",
    "Maintain suitable spacing between rice plants.",
    "Use locally recommended resistant or tolerant varieties.",
    "Conserve natural enemies and beneficial insects.",
    "Monitor the field regularly for early signs of infestation.",
    "Follow synchronized planting and integrated pest management practices."
]

# --------------------------------------------------
# FOLLOW-UP
# --------------------------------------------------

recommendation["follow_up"] = (
    "Inspect the base of rice plants regularly. Record hopper numbers, "
    "hopper burn symptoms and natural enemy activity. Reassess the "
    "infestation before considering further intervention."
)

# --------------------------------------------------
# REFERENCE SOURCES
# --------------------------------------------------

recommendation["sources"] = [
    {
        "name": "ICAR-NIPHM - Integrated Pest Management Package for Rice",
        "url": "https://www.niphm.gov.in/IPMPackages/Rice.pdf"
    },
    {
        "name": "Government of India - IPM Package for Rice Brown Plant Hopper",
        "url": "https://ppqs.gov.in/sites/default/files/pop_for_managment_of_rice_bph.pdf"
    },
    {
        "name": "Tamil Nadu Agricultural University - Brown Plant Hopper",
        "url": "https://agritech.tnau.ac.in/expert_system/paddy/cppests_BPH.html"
    },
    {
        "name": "ICAR-NBAIR - BIPM in Rice: Brown Plant Hopper",
        "url": "https://databases.nbair.res.in/rice/pest_description.php?user_id=3"
    }
]

recommendation["last_verified"] = date.today().isoformat()

# --------------------------------------------------
# SAVE DATABASE
# --------------------------------------------------

with open(DATA_PATH, "w", encoding="utf-8") as file:
    json.dump(data, file, indent=4, ensure_ascii=False)

# --------------------------------------------------
# VERIFY UPDATE
# --------------------------------------------------

with open(DATA_PATH, "r", encoding="utf-8") as file:
    updated_data = json.load(file)

updated_record = updated_data[PEST_NAME]

required_fields = [
    "symptoms",
    "affected_crops",
    "damage",
    "management",
    "treatment_plan",
    "inspection_schedule",
    "severity_guidance",
    "products",
    "estimated_cost",
    "prevention",
    "follow_up",
    "sources",
    "last_verified"
]

missing_fields = [
    field for field in required_fields
    if field not in updated_record
]

if missing_fields:
    raise ValueError(
        f"Missing fields after update: {missing_fields}"
    )

print("\nBrown Plant Hopper recommendations updated successfully!")

print("Pest:", updated_record["common_name"])
print("Scientific name:", updated_record["scientific_name"])
print("Status:", updated_record["status"])

print("\nUpdated sections:")
for field in required_fields:
    print(f" - {field}")

print("\nManagement options:")
for method, items in updated_record["management"].items():
    print(f"{method.title()}: {len(items)} entries")

print("\nBackup created:", BACKUP_PATH.name)
print("Total pest records:", len(updated_data))
print("\nDatabase verification successful!")
