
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
    f"pest_recommendations_before_gall_midge_"
    f"{datetime.now():%Y%m%d_%H%M%S}.json"
)

PEST_NAME = "rice gall midge"


# ==================================================
# LOAD DATABASE
# ==================================================

if not DATA_PATH.exists():
    raise FileNotFoundError(f"Database not found: {DATA_PATH}")

with open(DATA_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if PEST_NAME not in data:
    raise KeyError(f"Pest class not found: {PEST_NAME}")

if not isinstance(data[PEST_NAME], dict):
    raise TypeError("Rice Gall Midge record is not a JSON object.")


# ==================================================
# CREATE BACKUP
# ==================================================

shutil.copy2(DATA_PATH, BACKUP_PATH)


# ==================================================
# UPDATE EXISTING RECORD
# ==================================================

recommendation = data[PEST_NAME]

recommendation["status"] = "verified"
recommendation["common_name"] = "Rice Gall Midge"
recommendation["scientific_name"] = "Orseolia oryzae"


# ==================================================
# SYMPTOMS
# ==================================================

recommendation["symptoms"] = [
    "The central leaf of an affected rice tiller develops into a hollow, tubular structure called a silver shoot or onion shoot.",
    "The gall is usually pale green, whitish or silvery and resembles an onion leaf.",
    "The maggot feeds near the growing point at the base of the rice shoot.",
    "Affected tillers may become stunted and fail to produce normal panicles.",
    "Infested plants may show excessive tillering and abnormal shoot growth.",
    "The symptoms can occur from the nursery stage through the vegetative growth stages."
]


# ==================================================
# AFFECTED CROPS
# ==================================================

recommendation["affected_crops"] = ["Rice"]


# ==================================================
# DAMAGE
# ==================================================

recommendation["damage"] = (
    "Rice Gall Midge (Orseolia oryzae) is a gall-forming insect pest. "
    "Its maggot feeds near the growing point of rice tillers and causes "
    "a hollow tubular gall known as a silver shoot or onion shoot. "
    "Affected tillers generally fail to produce normal panicles, "
    "reducing the number of productive tillers and potentially affecting yield."
)


# ==================================================
# MANAGEMENT METHODS
# ==================================================

recommendation["management"] = {

    "cultural": [
        "Use locally recommended resistant or tolerant rice varieties.",
        "Prefer timely or early planting according to the regional crop calendar.",
        "Avoid unnecessarily delayed transplanting in areas prone to gall midge.",
        "Harvest the crop and plough the field promptly after harvest where recommended.",
        "Remove alternate grass hosts and wild rice around the field where practical and recommended.",
        "Avoid staggered planting across neighbouring fields where coordinated planting is feasible.",
        "Apply balanced fertilizers, including potash, according to soil testing and local recommendations.",
        "Use light traps to monitor adult midge activity; do not treat trap catches alone as proof that chemical intervention is required."
    ],

    "biological": [
        "Conserve Platygaster oryzae, an important parasitoid associated with rice gall midge.",
        "Where locally recommended, use parasitized galls containing Platygaster oryzae for biological management.",
        "Conserve other naturally occurring parasitoid wasps that attack gall midge stages.",
        "Protect spider predators such as Tetragnatha and Argiope in the rice ecosystem.",
        "Avoid unnecessary broad-spectrum insecticide applications that may harm beneficial organisms.",
        "Consult local agricultural extension personnel before arranging parasitoid releases."
    ],

    "organic": [
        "Prioritize resistant varieties, timely planting, field sanitation and natural-enemy conservation as non-chemical IPM measures.",
        "Use locally validated organic rice production practices and approved inputs where applicable.",
        "Do not assume that a general neem or botanical preparation will control larvae protected inside the gall.",
        "No species-specific organic spray dose is included because a suitable verified recommendation has not been established in this database."
    ],

    "chemical": [
        "Chemical intervention should be considered only after confirming gall midge infestation and assessing the affected crop stage.",
        "Use the locally applicable economic threshold and seek advice from an agricultural extension officer.",
        "Select only products currently registered in India for the rice crop and the specific pest.",
        "Check current CIBRC registration and the approved product label before considering any pesticide.",
        "Follow the approved label for application method, dose, protective equipment and waiting period.",
        "Do not use an old recommendation from an agricultural webpage as proof that a pesticide is currently registered.",
        "Do not apply pesticides solely because the image classification model predicts rice gall midge."
    ]
}


# ==================================================
# TREATMENT TIMELINE
# ==================================================

recommendation["treatment_plan"] = {

    "immediate_action": [
        "Inspect the rice nursery and field for abnormal central leaves.",
        "Look for hollow tubular silver shoots or onion-like galls.",
        "Check whether affected tillers are failing to produce normal leaves or panicles.",
        "Record the number of affected hills and silver shoots in representative field areas.",
        "Check the crop growth stage and note the locations of affected patches.",
        "Confirm the symptoms with a local agricultural expert if identification is uncertain."
    ],

    "short_term_action": [
        "Continue field monitoring and record the percentage of affected tillers or silver shoots.",
        "Compare observations with the locally applicable gall midge economic threshold.",
        "Remove and manage affected plant material only as advised by local crop protection guidance.",
        "Monitor adult activity using suitable light traps.",
        "Conserve naturally occurring parasitoids and predators.",
        "Review fertilizer and water management practices.",
        "Seek extension advice if infestation continues to increase."
    ],

    "long_term_action": [
        "Choose locally recommended resistant or tolerant rice varieties for subsequent seasons.",
        "Follow timely planting and transplanting schedules.",
        "Avoid staggered planting where coordinated planting is possible.",
        "Remove alternate grass hosts and wild rice around fields where practical.",
        "Plough promptly after harvest when recommended by local IPM guidance.",
        "Maintain balanced fertilizer application based on soil and crop requirements.",
        "Continue integrated pest management and seasonal monitoring."
    ]
}


# ==================================================
# INSPECTION SCHEDULE
# ==================================================

recommendation["inspection_schedule"] = [

    {
        "stage": "Nursery and early crop inspection",
        "action": (
            "Inspect young rice plants for abnormal central leaves, "
            "swelling near the shoot base and early silver shoot symptoms."
        )
    },

    {
        "stage": "Regular vegetative-stage monitoring",
        "action": (
            "Inspect representative hills for tubular galls. "
            "Record silver shoots and calculate the percentage of affected tillers."
        )
    },

    {
        "stage": "After management",
        "action": (
            "Reinspect the field for newly appearing silver shoots, "
            "record affected areas and assess crop development. "
            "Remember that an already formed gall does not become a normal productive tiller."
        )
    }
]


# ==================================================
# SEVERITY AND MONITORING GUIDANCE
# ==================================================

recommendation["severity_guidance"] = [

    {
        "monitoring_reference": "NIPHM Rice IPM Package",
        "crop_stage": "Early to late tillering",
        "threshold": "1 gall per square metre or 10% silver shoots",
        "note": (
            "This is a published monitoring threshold in the NIPHM rice IPM package. "
            "Confirm the appropriate regional and crop-stage recommendation before intervention."
        )
    },

    {
        "monitoring_reference": "TNAU Rice Crop Protection Guidance",
        "crop_stage": "General field monitoring",
        "threshold": "10% silver shoots",
        "note": (
            "TNAU lists 10% silver shoots as an economic threshold. "
            "Thresholds may differ by region, crop stage and local guidance."
        )
    },

    {
        "monitoring_indicator": "Early infestation",
        "signs": (
            "A small number of silver shoots or tubular galls in the field. "
            "Record the affected hills and continue monitoring."
        )
    },

    {
        "monitoring_indicator": "Increasing infestation",
        "signs": (
            "Increasing numbers of silver shoots, affected tillers and "
            "patches of plants failing to produce normal panicles."
        )
    }
]


# ==================================================
# PRODUCTS
# ==================================================

recommendation["products"] = []

# No commercial product is listed until current crop- and pest-specific
# registration and label information has been verified.


# ==================================================
# ESTIMATED COST
# ==================================================

recommendation["estimated_cost"] = {
    "minimum": None,
    "maximum": None,
    "currency": "INR",
    "note": (
        "Cost information is pending verification of locally available "
        "and approved management options."
    )
}


# ==================================================
# PREVENTION
# ==================================================

recommendation["prevention"] = [
    "Grow locally recommended resistant or tolerant rice varieties.",
    "Follow timely planting and transplanting schedules.",
    "Avoid staggered planting where coordinated planting is feasible.",
    "Remove alternate grass hosts and wild rice where practical.",
    "Maintain field sanitation after harvest.",
    "Apply balanced fertilizers according to soil testing and local recommendations.",
    "Conserve natural parasitoids and predators.",
    "Monitor rice fields regularly, especially during vulnerable vegetative stages."
]


# ==================================================
# FOLLOW-UP
# ==================================================

recommendation["follow_up"] = (
    "Continue inspecting rice hills for silver shoots and tubular galls. "
    "Record the percentage of affected tillers and compare it with the "
    "locally applicable economic threshold. Monitor crop growth and "
    "natural enemies. Consult agricultural extension personnel before "
    "deciding on chemical intervention."
)


# ==================================================
# SOURCES
# ==================================================

recommendation["sources"] = [

    {
        "name": "ICAR-NBAIR - Rice Gall Midge",
        "url": "https://databases.nbair.res.in/rice/pest_description.php?user_id=5"
    },

    {
        "name": "TNAU - Rice Gall Midge Identification and Management",
        "url": "https://agritech.tnau.ac.in/expert_system/paddy/cppests_gallmidge.html"
    },

    {
        "name": "TNAU - Rice Crop Protection",
        "url": "https://www.agritech.tnau.ac.in/crop_protection/rice/crop_prot_crop_insectpest%20_cereals_paddy_m2.html"
    },

    {
        "name": "NIPHM - Integrated Pest Management Package for Rice",
        "url": "https://niphm.gov.in/IPMPackages/Rice.pdf"
    },

    {
        "name": "Kerala Agricultural University - Rice Gall Midge",
        "url": "https://www.celkau.in/Crops/cereals/rice/gallmidge.php"
    },

    {
        "name": "TNAU - Organic Farming and Rice Gall Midge Management",
        "url": "https://www.agritech.tnau.ac.in/org_farm/orgfarm_agripest_rice.html"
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
    raise ValueError(
        f"Missing fields: {missing_fields}"
    )

if len(updated_data) != 102:
    raise ValueError(
        f"Expected 102 pest records, found {len(updated_data)}"
    )


# ==================================================
# DISPLAY RESULTS
# ==================================================

print("\nRice Gall Midge updated successfully!")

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
