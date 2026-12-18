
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
    f"pest_recommendations_before_small_bph_"
    f"{datetime.now():%Y%m%d_%H%M%S}.json"
)

PEST_NAME = "small brown plant hopper"

# --------------------------------------------------
# LOAD DATABASE
# --------------------------------------------------

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Database not found: {DATA_PATH}"
    )

with open(DATA_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if PEST_NAME not in data:
    raise KeyError(
        f"Pest class not found: {PEST_NAME}"
    )

# --------------------------------------------------
# BACKUP
# --------------------------------------------------

shutil.copy2(DATA_PATH, BACKUP_PATH)

# --------------------------------------------------
# SMALL BROWN PLANT HOPPER
# Scientific name: Laodelphax striatellus
# --------------------------------------------------

recommendation = data[PEST_NAME]

recommendation["status"] = "verified"

recommendation["common_name"] = (
    "Small Brown Plant Hopper (SBPH)"
)

recommendation["scientific_name"] = (
    "Laodelphax striatellus"
)

recommendation["verification_note"] = (
    "Identification, host association and general biology are "
    "supported by references. India-specific economic thresholds "
    "and treatment recommendations have not been verified. "
    "This record provides conservative monitoring guidance only."
)

# --------------------------------------------------
# SYMPTOMS
# --------------------------------------------------

recommendation["symptoms"] = [
    "Small brown planthoppers may be found feeding on rice plants.",
    "Nymphs and adults use piercing-sucking mouthparts to feed on plant sap.",
    "Heavy populations can weaken rice plants and cause economic damage.",
    "The insect is capable of transmitting rice stripe virus and rice streaked dwarf virus.",
    "Visual identification should be confirmed by examining insect characteristics because similar planthopper species can occur together."
]

# --------------------------------------------------
# AFFECTED CROPS
# --------------------------------------------------

recommendation["affected_crops"] = [
    "Rice"
]

# --------------------------------------------------
# DAMAGE
# --------------------------------------------------

recommendation["damage"] = (
    "Small Brown Plant Hopper (Laodelphax striatellus) feeds on "
    "plant sap and can damage rice under high population densities. "
    "It is also a vector of rice stripe virus and rice streaked "
    "dwarf virus. The species has been recorded on rice in India, "
    "including an historical record from Punjab. Local occurrence "
    "and severity should be confirmed by an agricultural expert."
)

# --------------------------------------------------
# MANAGEMENT
# Conservative guidance only.
# Do not copy BPH-specific thresholds or treatments.
# --------------------------------------------------

recommendation["management"] = {

    "cultural": [
        "Inspect rice plants regularly for planthoppers, especially around the lower portions of plants.",
        "Record the number of insects observed and the location of affected plants.",
        "Monitor for unusual yellowing, stunting and other symptoms that may indicate virus infection.",
        "Maintain field records of pest observations and crop growth stages.",
        "Seek confirmation from a qualified agricultural expert when small brown plant hopper is suspected."
    ],

    "biological": [],

    "organic": [],

    "chemical": [
        "No species-specific chemical treatment recommendation has been verified for this record.",
        "Do not apply pesticides solely on the basis of the AI prediction.",
        "Do not use Brown Plant Hopper pesticide thresholds or treatment schedules as a substitute for Small Brown Plant Hopper guidance.",
        "Before any chemical intervention, confirm the insect species and consult the local agricultural extension office.",
        "Use only products currently registered for the specific pest and crop, following the approved product label."
    ]
}

# --------------------------------------------------
# TREATMENT TIMELINE
# --------------------------------------------------

recommendation["treatment_plan"] = {

    "immediate_action": [
        "Inspect rice plants and look for small brown planthoppers.",
        "Collect clear photographs or specimens for expert identification.",
        "Record the affected field area and number of insects observed.",
        "Check for yellowing, stunting and possible virus-associated symptoms.",
        "Do not apply pesticides based only on the model prediction."
    ],

    "short_term_action": [
        "Repeat field inspections and record whether insect numbers are increasing.",
        "Check affected plants for signs of possible virus infection.",
        "Confirm identification with a local agricultural extension officer or entomologist.",
        "Avoid unnecessary insecticide applications until the pest is confirmed.",
        "Follow locally validated rice pest management advice."
    ],

    "long_term_action": [
        "Maintain regular pest surveillance throughout the growing season.",
        "Keep records of pest occurrence and affected field locations.",
        "Use locally recommended healthy planting material and crop management practices.",
        "Consult agricultural experts about locally suitable resistant or tolerant varieties.",
        "Update the management plan when India-specific research or extension guidance becomes available."
    ]
}

# --------------------------------------------------
# INSPECTION SCHEDULE
# --------------------------------------------------

recommendation["inspection_schedule"] = [

    {
        "stage": "Initial inspection",
        "action": (
            "Inspect rice plants for planthoppers and collect "
            "specimens or photographs for identification."
        )
    },

    {
        "stage": "Follow-up inspection",
        "action": (
            "Reinspect representative field locations and record "
            "changes in insect numbers and crop symptoms."
        )
    },

    {
        "stage": "Expert verification",
        "action": (
            "Obtain confirmation of species identity and locally "
            "appropriate management advice."
        )
    }
]

# --------------------------------------------------
# SEVERITY GUIDANCE
# No verified India-specific threshold available.
# --------------------------------------------------

recommendation["severity_guidance"] = []

# --------------------------------------------------
# PRODUCTS AND COST
# --------------------------------------------------

recommendation["products"] = []

recommendation["estimated_cost"] = {

    "minimum": None,
    "maximum": None,
    "currency": "INR",

    "note": (
        "No species-specific product or treatment cost has been "
        "verified. Cost estimation is pending reliable local guidance."
    )
}

# --------------------------------------------------
# PREVENTION
# --------------------------------------------------

recommendation["prevention"] = [

    "Monitor rice fields regularly for planthopper activity.",
    "Record unusual crop symptoms and pest occurrence.",
    "Confirm the identity of suspected planthopper species.",
    "Follow locally recommended rice crop management practices.",
    "Seek agricultural extension advice when pest populations increase."
]

# --------------------------------------------------
# FOLLOW-UP
# --------------------------------------------------

recommendation["follow_up"] = (
    "Continue field monitoring and record insect numbers and crop "
    "symptoms. Obtain expert confirmation of species identity. "
    "Use locally validated management recommendations before "
    "considering any treatment."
)

# --------------------------------------------------
# REFERENCE SOURCES
# --------------------------------------------------

recommendation["sources"] = [

    {
        "name": (
            "Zoological Survey of India - Population Studies of "
            "Small Brown Plant Hopper in India"
        ),
        "url": (
            "https://faunaofindia.nic.in/PDFVolumes/spb/010/index.pdf"
        )
    },

    {
        "name": (
            "National Agricultural Biotechnology Information Center - "
            "Laodelphax striatellus"
        ),
        "url": (
            "https://nabic.rda.go.kr/oldnb/genome/nolog/"
            "introductionPage.do?projectNo=11"
        )
    },

    {
        "name": (
            "NSW Department of Primary Industries - "
            "Small Brown Planthopper Identification"
        ),
        "url": (
            "https://idtools.dpi.nsw.gov.au/keys/cicadell/"
            "delphacidae/lstriatellus.htm"
        )
    }
]

# --------------------------------------------------
# VERIFICATION DATE
# --------------------------------------------------

recommendation["last_verified"] = date.today().isoformat()

# --------------------------------------------------
# SAVE DATABASE
# --------------------------------------------------

with open(DATA_PATH, "w", encoding="utf-8") as file:
    json.dump(
        data,
        file,
        indent=4,
        ensure_ascii=False
    )

# --------------------------------------------------
# VERIFY DATABASE UPDATE
# --------------------------------------------------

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
    field
    for field in required_fields
    if field not in updated_record
]

if missing_fields:
    raise ValueError(
        f"Missing fields: {missing_fields}"
    )

print("\nSmall Brown Plant Hopper updated successfully!")

print("Pest:", updated_record["common_name"])

print(
    "Scientific name:",
    updated_record["scientific_name"]
)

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
    "Severity thresholds:",
    len(updated_record["severity_guidance"])
)

print("\nBackup created:", BACKUP_PATH.name)

print("Total pest records:", len(updated_data))

print("\nDatabase verification successful!")
