
import json
import shutil
from pathlib import Path
from datetime import date, datetime

# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "pest_recommendations.json"

PEST_NAME = "aphids"

BACKUP_PATH = BASE_DIR / (
    f"pest_recommendations_before_aphids_"
    f"{datetime.now():%Y%m%d_%H%M%S}.json"
)


# ==================================================
# LOAD DATABASE
# ==================================================

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Database not found: {DATA_PATH}")

with open(DATA_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if PEST_NAME not in data:
    raise KeyError(
        f"Class '{PEST_NAME}' not found. "
        "Check the exact class name in pest_classes.json."
    )

if not isinstance(data[PEST_NAME], dict):
    raise TypeError("Aphids record must be a JSON object.")


# ==================================================
# BACKUP
# ==================================================

shutil.copy2(DATA_PATH, BACKUP_PATH)


# ==================================================
# UPDATE EXISTING RECORD
# ==================================================

recommendation = data[PEST_NAME]

# Aphids is a broad group containing many species.
# Keep status as needs_research until crop and species
# specific recommendations are verified.

recommendation["status"] = "needs_research"
recommendation["common_name"] = "Aphids"
recommendation["scientific_name"] = "Multiple species"


# ==================================================
# SYMPTOMS
# ==================================================

recommendation["symptoms"] = [
    "Small, soft-bodied insects may be visible in clusters on young shoots, leaves and stems.",
    "Affected leaves may curl, wrinkle or become distorted.",
    "Heavy feeding can cause yellowing and reduced plant growth.",
    "Some aphid species produce sticky honeydew on leaves and stems.",
    "Black sooty mould may develop on honeydew-covered plant surfaces.",
    "Ant activity around plants may indicate the presence of honeydew-producing aphids.",
    "Some aphid species can transmit plant viruses."
]


# ==================================================
# AFFECTED CROPS
# ==================================================

recommendation["affected_crops"] = [
    "Multiple crops, depending on aphid species"
]


# ==================================================
# DAMAGE
# ==================================================

recommendation["damage"] = (
    "Aphids are small sap-sucking insects belonging to the "
    "superfamily Aphidoidea. Different species attack different "
    "crops and plant parts. Feeding can cause leaf curling, "
    "yellowing, distorted growth and reduced plant vigour. "
    "Honeydew production may encourage sooty mould, while certain "
    "species can transmit plant viruses. Crop-specific identification "
    "is necessary before selecting a treatment."
)


# ==================================================
# MANAGEMENT
# ==================================================

recommendation["management"] = {

    "cultural": [
        "Inspect young leaves, shoots and stems regularly for aphid colonies.",
        "Remove heavily infested plant parts where practical and appropriate for the crop.",
        "Control weeds that may act as alternate hosts after identifying the relevant crop and aphid species.",
        "Avoid excessive nitrogen fertilization, which can encourage tender plant growth.",
        "Maintain suitable plant spacing and field sanitation.",
        "Use crop varieties with locally documented aphid resistance or tolerance where available.",
        "Avoid unnecessary movement of infested planting material between fields."
    ],

    "biological": [
        "Conserve ladybird beetles such as Coccinella species that prey on aphids.",
        "Conserve green lacewing larvae such as Chrysoperla carnea.",
        "Protect hoverfly larvae, which feed on aphid colonies.",
        "Conserve parasitoid wasps such as Aphidius and Diaeretiella species where they occur.",
        "Avoid unnecessary broad-spectrum pesticide applications that may destroy natural enemies.",
        "Encourage suitable flowering vegetation near fields where locally recommended to support beneficial insects."
    ],

    "organic": [
        "Neem-based botanical products may be considered only where they are suitable for the identified crop and aphid species.",
        "Neem seed kernel extract is included in some Indian crop-specific IPM guidance for aphids and other sucking pests.",
        "Use only correctly prepared and locally validated botanical formulations.",
        "Do not assume that one botanical treatment is effective for every aphid species or crop.",
        "Check crop safety and local agricultural recommendations before using any botanical preparation."
    ],

    "chemical": [
        "Do not select an insecticide based only on the generic AI prediction 'aphids'.",
        "First identify the affected crop and, where possible, the aphid species.",
        "Assess infestation levels and natural enemy populations before considering chemical intervention.",
        "Use only products currently registered in India for the specific crop and target pest.",
        "Verify current CIBRC registration and the approved product label.",
        "Follow the approved label for dose, application method, protective equipment and waiting period.",
        "Avoid unnecessary broad-spectrum insecticides and follow resistance-management guidance."
    ]
}


# ==================================================
# TREATMENT TIMELINE
# ==================================================

recommendation["treatment_plan"] = {

    "immediate_action": [
        "Inspect the undersides of young leaves and growing shoots.",
        "Look for clusters of small soft-bodied insects.",
        "Check for curled leaves, honeydew and sooty mould.",
        "Record the affected plants and field locations.",
        "Identify the crop and attempt to establish the aphid species.",
        "Look for ladybird beetles, lacewings, hoverflies and parasitoid activity.",
        "Do not apply a pesticide solely from an AI image prediction."
    ],

    "short_term_action": [
        "Repeat field inspections and record changes in aphid populations.",
        "Check whether infestation is spreading to new shoots or plants.",
        "Remove heavily infested plant parts where appropriate.",
        "Review fertilizer practices and avoid excessive nitrogen.",
        "Conserve natural enemies and avoid unnecessary broad-spectrum sprays.",
        "Consult crop-specific agricultural extension guidance before selecting a treatment."
    ],

    "long_term_action": [
        "Use locally recommended resistant or tolerant crop varieties where available.",
        "Maintain regular pest monitoring throughout the growing season.",
        "Manage alternate weed hosts based on the identified aphid species.",
        "Follow balanced fertilizer and crop management practices.",
        "Conserve beneficial insects and parasitoids.",
        "Use integrated pest management based on the crop and confirmed pest identity."
    ]
}


# ==================================================
# INSPECTION SCHEDULE
# ==================================================

recommendation["inspection_schedule"] = [

    {
        "stage": "Initial inspection",
        "action": (
            "Inspect young leaves, stems and shoots for aphid colonies, "
            "leaf curling and honeydew."
        )
    },

    {
        "stage": "Regular monitoring",
        "action": (
            "Record aphid presence on representative plants. "
            "Check whether colonies are increasing and observe natural enemies."
        )
    },

    {
        "stage": "After management",
        "action": (
            "Reinspect affected plants, assess new growth and record "
            "changes in aphid populations and natural enemy activity."
        )
    }
]


# ==================================================
# SEVERITY GUIDANCE
# ==================================================

recommendation["severity_guidance"] = [

    {
        "monitoring_indicator": "Low observed infestation",
        "signs": (
            "A few aphids are present on isolated plants, "
            "with little visible plant damage."
        ),
        "action": (
            "Continue monitoring and conserve natural enemies."
        )
    },

    {
        "monitoring_indicator": "Increasing infestation",
        "signs": (
            "Aphid colonies are spreading across young shoots "
            "or multiple plants."
        ),
        "action": (
            "Record infestation levels and seek crop-specific "
            "extension guidance."
        )
    },

    {
        "monitoring_indicator": "Heavy visible infestation",
        "signs": (
            "Extensive colonies, leaf curling, yellowing, "
            "honeydew or sooty mould are visible."
        ),
        "action": (
            "Confirm the aphid species and crop-specific economic "
            "threshold before choosing management."
        )
    },

    {
        "monitoring_note": (
            "No universal economic threshold is provided because "
            "thresholds differ between aphid species and crops."
        )
    }
]


# ==================================================
# PRODUCTS
# ==================================================

recommendation["products"] = []

# Do not add generic products or pesticide doses.
# Product selection requires crop- and species-specific verification.


# ==================================================
# ESTIMATED COST
# ==================================================

recommendation["estimated_cost"] = {

    "minimum": None,

    "maximum": None,

    "currency": "INR",

    "note": (
        "Cost information is pending identification of the aphid "
        "species, affected crop and locally appropriate treatment."
    )
}


# ==================================================
# PREVENTION
# ==================================================

recommendation["prevention"] = [
    "Inspect planting material and young plants before introducing them into fields.",
    "Monitor the undersides of leaves and growing shoots regularly.",
    "Avoid excessive nitrogen fertilizer application.",
    "Maintain suitable crop spacing and field sanitation.",
    "Manage alternate weed hosts based on crop-specific guidance.",
    "Conserve ladybird beetles, lacewings, hoverflies and parasitoids.",
    "Use resistant or tolerant varieties where locally recommended.",
    "Avoid unnecessary pesticide applications."
]


# ==================================================
# FOLLOW-UP
# ==================================================

recommendation["follow_up"] = (
    "Continue monitoring aphid colonies and plant damage. "
    "Record affected plants and observe natural enemy populations. "
    "Confirm the crop and aphid species before selecting a treatment. "
    "Consult local agricultural extension personnel for crop-specific "
    "thresholds and approved management options."
)


# ==================================================
# SOURCES
# ==================================================

recommendation["sources"] = [

    {
        "name": "NIPHM - AESA Based IPM Package for Curry Leaf",
        "url": "https://www.niphm.gov.in/IPMPackages/Curryleaf.pdf",
        "note": (
            "Crop-specific information on aphid natural enemies "
            "and integrated pest management."
        )
    },

    {
        "name": "APEDA Farmer Connect - Integrated Pest Management",
        "url": "https://farmerconnect.apeda.gov.in/Home/IntegratedPestManagement",
        "note": (
            "Indian crop-specific examples of aphid management. "
            "Older pesticide entries must not be treated as current registration."
        )
    },

    {
        "name": "ICAR - Integrated Pest Management",
        "url": "https://icar.gov.in/en/integrated-pest-management-sustainable-approach-responsible-pest-management",
        "note": (
            "General principles of monitoring, prevention and integrated pest management."
        )
    },

    {
        "name": "ICAR-NRIIPM",
        "url": "https://www.nriipm.res.in/DirectorDesk.aspx",
        "note": (
            "Integrated pest management and crop-specific advisory principles."
        )
    }
]


# ==================================================
# VERIFICATION DATE
# ==================================================

recommendation["last_verified"] = date.today().isoformat()


# ==================================================
# SAVE DATABASE
# ==================================================

with open(DATA_PATH, "w", encoding="utf-8") as file:
    json.dump(
        data,
        file,
        indent=4,
        ensure_ascii=False
    )


# ==================================================
# VERIFY DATABASE
# ==================================================

with open(DATA_PATH, "r", encoding="utf-8") as file:
    updated_data = json.load(file)

updated_record = updated_data[PEST_NAME]

required_fields = [
    "status",
    "common_name",
    "scientific_name",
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
    raise ValueError(f"Missing fields: {missing_fields}")

if len(updated_data) != 102:
    raise ValueError(
        f"Expected 102 pest records, found {len(updated_data)}"
    )


# ==================================================
# DISPLAY RESULTS
# ==================================================

print("\nAphids recommendations updated successfully!")

print("Pest:", updated_record["common_name"])
print("Scientific name:", updated_record["scientific_name"])
print("Status:", updated_record["status"])

print("\nManagement options:")

for method, items in updated_record["management"].items():
    print(f"{method.title()}: {len(items)} entries")

print(
    "\nTreatment timeline sections:",
    len(updated_record["treatment_plan"])
)

print(
    "Inspection stages:",
    len(updated_record["inspection_schedule"])
)

print(
    "Severity guidance entries:",
    len(updated_record["severity_guidance"])
)

print(
    "Reference sources:",
    len(updated_record["sources"])
)

print("\nBackup created:", BACKUP_PATH.name)
print("Total pest records:", len(updated_data))

print("\nDatabase verification successful!")
