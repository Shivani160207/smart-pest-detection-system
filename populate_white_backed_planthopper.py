
import json
import shutil
from pathlib import Path
from datetime import date, datetime

# ==================================================
# FILE PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "pest_recommendations.json"

BACKUP_PATH = BASE_DIR / (
    f"pest_recommendations_before_wbph_"
    f"{datetime.now():%Y%m%d_%H%M%S}.json"
)

PEST_NAME = "white backed plant hopper"


# ==================================================
# LOAD DATABASE
# ==================================================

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


# ==================================================
# CREATE BACKUP
# ==================================================

shutil.copy2(DATA_PATH, BACKUP_PATH)


# ==================================================
# UPDATE EXISTING RECORD
# ==================================================

recommendation = data[PEST_NAME]

recommendation["status"] = "verified"

recommendation["common_name"] = (
    "White Backed Plant Hopper (WBPH)"
)

recommendation["scientific_name"] = "Sogatella furcifera"


# ==================================================
# SYMPTOMS
# ==================================================

recommendation["symptoms"] = [

    "Nymphs and adults are generally found feeding near the base of rice tillers.",

    "The insects suck sap from rice plants, causing weakening and stunted growth.",

    "Affected leaves may turn yellow and gradually dry from the tips.",

    "Heavy infestation can produce hopper burn, with irregular patches of drying plants.",

    "Severe infestation may cause extensive crop damage and plant death.",

    "The insect can transmit certain rice viral diseases, including rice grassy stunt and rice ragged stunt-associated diseases."
]


# ==================================================
# AFFECTED CROPS
# ==================================================

recommendation["affected_crops"] = [
    "Rice"
]


# ==================================================
# DAMAGE
# ==================================================

recommendation["damage"] = (
    "White Backed Plant Hopper (Sogatella furcifera) is a "
    "sap-sucking pest of rice. Nymphs and adults feed near "
    "the base of tillers, causing stunted growth, yellowing "
    "and drying. Severe infestation may cause hopper burn "
    "and significant crop damage. It can also transmit "
    "rice viral diseases."
)


# ==================================================
# MANAGEMENT METHODS
# ==================================================

recommendation["management"] = {

    "cultural": [

        "Avoid excessive application of nitrogen fertilizers.",

        "Apply nitrogen in balanced and split doses according to local recommendations.",

        "Maintain suitable plant spacing and avoid excessively dense planting.",

        "Use intermittent drainage where suitable and recommended for the rice field.",

        "Synchronize planting with neighbouring fields where feasible.",

        "Use locally recommended rice varieties with resistance or tolerance to WBPH.",

        "Monitor hopper populations using suitable light traps and field inspections.",

        "Remove post-harvest rice stubble and avoid ratooning where recommended by local agricultural guidance."
    ],

    "biological": [

        "Conserve Cyrtorhinus lividipennis, an important natural predator of planthopper eggs and young stages.",

        "Conserve spiders, ladybird beetles, ground beetles and other beneficial predators.",

        "Anagrus species are reported as egg parasitoids of planthoppers.",

        "Pachygonatopus species are reported as biological control agents of planthoppers.",

        "Avoid unnecessary broad-spectrum insecticide applications that can destroy natural enemies.",

        "Monitor the balance between pest populations and natural enemy populations."
    ],

    "organic": [

        "Neem-based botanical preparations may be considered under locally validated rice IPM guidance.",

        "Neem seed kernel extract (NSKE) is included in TNAU botanical management guidance for WBPH.",

        "Andrographis paniculata botanical preparations are mentioned in TNAU guidance.",

        "Garlic, ginger and chilli-based botanical extracts are also mentioned in TNAU guidance.",

        "Use only correctly prepared and locally recommended botanical formulations.",

        "Monitor pest populations after botanical management and consult local agricultural experts if infestation continues."
    ],

    "chemical": [

        "Consider chemical intervention only after confirming the pest and assessing field infestation.",

        "Use the locally applicable economic threshold and consider the abundance of natural predators.",

        "Select only insecticides currently registered for the specific pest and rice crop in India.",

        "Verify the current CIBRC registration and approved product label before selecting a pesticide.",

        "Follow the approved label for application method, dose, protective equipment and waiting period.",

        "Avoid unnecessary broad-spectrum insecticides because they may destroy natural enemies and contribute to pest resurgence.",

        "Do not apply pesticides solely on the basis of the AI prediction."
    ]
}


# ==================================================
# TREATMENT TIMELINE
# ==================================================

recommendation["treatment_plan"] = {

    "immediate_action": [

        "Inspect the lower portions of rice plants and tillers for nymphs and adult WBPH.",

        "Look for yellowing leaves, stunted growth and early hopper burn symptoms.",

        "Count the number of hoppers on representative rice tillers.",

        "Observe the presence of spiders and other beneficial insects.",

        "Record affected field locations and the crop growth stage.",

        "Confirm pest identification before considering any treatment."
    ],

    "short_term_action": [

        "Repeat field inspections and record changes in hopper populations.",

        "Compare observed hopper numbers with locally applicable monitoring thresholds.",

        "Avoid excessive nitrogen fertilizer application.",

        "Maintain suitable water management and field spacing.",

        "Conserve natural predators and parasitoids.",

        "Consider locally validated botanical or biological management options.",

        "Consult agricultural extension personnel if pest populations continue to increase."
    ],

    "long_term_action": [

        "Use locally recommended resistant or tolerant rice varieties.",

        "Follow balanced and split fertilizer application.",

        "Coordinate planting schedules with neighbouring farmers where feasible.",

        "Maintain suitable post-harvest field sanitation.",

        "Monitor rice fields regularly throughout the growing season.",

        "Adopt integrated pest management practices to reduce future infestation and protect beneficial insects."
    ]
}


# ==================================================
# INSPECTION SCHEDULE
# ==================================================

recommendation["inspection_schedule"] = [

    {
        "stage": "Initial inspection",

        "action": (
            "Inspect the base of rice tillers for nymphs and adults. "
            "Record hopper numbers and observe natural enemies."
        )
    },

    {
        "stage": "Regular monitoring",

        "action": (
            "Recount hoppers at representative field locations. "
            "Check for yellowing, stunted growth and hopper burn."
        )
    },

    {
        "stage": "After management",

        "action": (
            "Inspect the field again to assess hopper population "
            "changes, crop recovery and natural enemy activity."
        )
    }
]


# ==================================================
# SEVERITY AND MONITORING GUIDANCE
# ==================================================

recommendation["severity_guidance"] = [

    {
        "monitoring_reference": "TNAU WBPH economic threshold guidance",

        "condition": "When predatory spiders are absent",

        "threshold": "1 hopper per tiller",

        "note": (
            "TNAU lists this as an economic threshold reference. "
            "Confirm its applicability to the local crop stage and "
            "field conditions before taking management decisions."
        )
    },

    {
        "monitoring_reference": "TNAU WBPH economic threshold guidance",

        "condition": (
            "When one predatory spider per hill is present"
        ),

        "threshold": "2 hoppers per tiller",

        "note": (
            "TNAU lists this threshold under the stated predator "
            "condition. Use local agricultural extension advice "
            "before deciding on intervention."
        )
    },

    {
        "monitoring_indicator": "Early infestation",

        "signs": (
            "Presence of hoppers near the plant base without "
            "extensive visible crop damage."
        )
    },

    {
        "monitoring_indicator": "Severe infestation",

        "signs": (
            "Increasing hopper numbers, yellowing, stunted growth "
            "and visible patches of hopper burn."
        )
    }
]


# ==================================================
# PRODUCT RECOMMENDATIONS
# ==================================================

recommendation["products"] = []

# No individual commercial product is listed here.
# Current registration and crop-specific label verification
# are required before adding products.


# ==================================================
# ESTIMATED COST
# ==================================================

recommendation["estimated_cost"] = {

    "minimum": None,

    "maximum": None,

    "currency": "INR",

    "note": (
        "Treatment cost information is pending verification "
        "of currently registered products and local application prices."
    )
}


# ==================================================
# PREVENTION
# ==================================================

recommendation["prevention"] = [

    "Avoid excessive nitrogen fertilizer application.",

    "Maintain suitable spacing between rice plants.",

    "Use locally recommended resistant or tolerant rice varieties.",

    "Monitor the base of rice plants regularly.",

    "Conserve spiders, parasitoids and other natural enemies.",

    "Follow synchronized planting and suitable crop management practices.",

    "Maintain field sanitation after harvesting.",

    "Avoid unnecessary pesticide applications that may cause pest resurgence."
]


# ==================================================
# FOLLOW-UP
# ==================================================

recommendation["follow_up"] = (
    "Inspect rice tillers regularly and record hopper numbers. "
    "Monitor the presence of natural enemies and signs of hopper burn. "
    "Compare field observations with locally applicable thresholds. "
    "Reassess the infestation after management and consult agricultural "
    "extension personnel before further intervention."
)


# ==================================================
# REFERENCE SOURCES
# ==================================================

recommendation["sources"] = [

    {
        "name": (
            "ICAR-NBAIR - White Backed Plant Hopper"
        ),

        "url": (
            "https://databases.nbair.res.in/rice/"
            "pest_description.php?user_id=4"
        )
    },

    {
        "name": (
            "TNAU - White Backed Plant Hopper Management"
        ),

        "url": (
            "https://agritech.tnau.ac.in/govt_schemes_services/"
            "aas/paddy_ex1.html"
        )
    },

    {
        "name": (
            "TNAU - Rice Crop Protection"
        ),

        "url": (
            "https://agritech.tnau.ac.in/crop_protection/rice/"
            "crop_prot_crop_insectpest%20_cereals_paddy_m13.html"
        )
    },

    {
        "name": (
            "NIPHM - Integrated Pest Management Package for Rice"
        ),

        "url": (
            "https://www.niphm.gov.in/IPMPackages/Rice.pdf"
        )
    },

    {
        "name": (
            "ICAR - Field Evaluation of Insecticides Against BPH and WBPH"
        ),

        "url": (
            "https://epubs.icar.org.in/index.php/IJAgS/"
            "article/view/105956"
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
# VERIFY UPDATED RECORD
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

    field
    for field in required_fields
    if field not in updated_record

]

if missing_fields:

    raise ValueError(
        f"Missing fields after update: {missing_fields}"
    )


# ==================================================
# DISPLAY RESULTS
# ==================================================

print("\nWhite Backed Plant Hopper updated successfully!")

print(
    "Pest:",
    updated_record["common_name"]
)

print(
    "Scientific name:",
    updated_record["scientific_name"]
)

print(
    "Status:",
    updated_record["status"]
)

print("\nManagement options:")

for method, items in updated_record["management"].items():

    print(
        f"{method.title()}: {len(items)} entries"
    )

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

print(
    "\nBackup created:",
    BACKUP_PATH.name
)

print(
    "Total pest records:",
    len(updated_data)
)

print("\nDatabase verification successful!")
