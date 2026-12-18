
import json
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

FILE_PATH = BASE_DIR / "data" / "pest_recommendations.json"

BACKUP_PATH = (
    BASE_DIR
    / "data"
    / "pest_recommendations_before_population.json"
)

# Load the existing database
with open(FILE_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

if not isinstance(data, dict):
    raise ValueError("Invalid pest recommendation database format.")


verified_records = {

    "rice leaf roller": {
        "status": "verified",
        "common_name": "Rice Leaf Roller (Leaf Folder)",

        "symptoms": [
            "Leaves folded longitudinally.",
            "Larvae feed on green leaf tissue from inside folded leaves.",
            "White streaks and dried patches appear on affected leaves."
        ],

        "affected_crops": ["Rice"],

        "damage": (
            "Feeding removes green leaf tissue and reduces the "
            "photosynthetic area. Severe infestation can affect crop growth."
        ),

        "management": {
            "cultural": [
                "Regularly inspect leaves for folding and feeding damage.",
                "Remove severely affected leaves where practical.",
                "Keep field bunds clean.",
                "Avoid excessive nitrogen fertilization."
            ],

            "biological": [
                "Conserve natural enemies in the field.",
                "Trichogramma parasitoids are included in rice IPM guidance."
            ],

            "chemical": [
                "Consider chemical control only when the locally "
                "recommended economic threshold is crossed.",
                "Use only a currently registered product approved "
                "for rice leaf folder in the relevant region.",
                "Follow the product label and local agricultural "
                "extension advice."
            ]
        },

        "prevention": [
            "Monitor the crop regularly.",
            "Maintain balanced fertilizer application.",
            "Conserve beneficial insects."
        ],

        "follow_up": (
            "Inspect the field for fresh folded leaves and active larvae. "
            "Reassess infestation before considering further intervention."
        ),

        "sources": [
            {
                "name": "TNAU - Paddy pest management",
                "url": "https://www.agritech.tnau.ac.in/govt_schemes_services/aas/paddy.html"
            },
            {
                "name": "NIPHM - Integrated Pest Management Package for Rice",
                "url": "https://www.niphm.gov.in/IPMPackages/Rice.pdf"
            }
        ]
    },


    "brown plant hopper": {
        "status": "verified",
        "common_name": "Brown Plant Hopper",

        "symptoms": [
            "Small brown insects are found near the base of rice plants.",
            "Infestation may cause yellowing and drying of plants.",
            "Severe infestation can produce hopper burn in patches."
        ],

        "affected_crops": ["Rice"],

        "damage": (
            "Nymphs and adults suck sap from rice plants. Heavy infestation "
            "can cause hopper burn and crop loss."
        ),

        "management": {
            "cultural": [
                "Avoid excessively close planting.",
                "Avoid excessive nitrogen fertilizer.",
                "Use intermittent drainage where suitable for the crop.",
                "Monitor insect populations near the plant base."
            ],

            "biological": [
                "Conserve natural predators such as spiders.",
                "Protect beneficial insects from unnecessary insecticide use."
            ],

            "chemical": [
                "Do not spray automatically based only on image identification.",
                "Consider treatment only when the locally recommended "
                "economic threshold is crossed.",
                "Use only currently registered products approved "
                "for the crop and pest, following the product label."
            ]
        },

        "prevention": [
            "Maintain optimum plant spacing.",
            "Use balanced nitrogen fertilizer.",
            "Monitor the base of plants regularly.",
            "Conserve natural enemies."
        ],

        "follow_up": (
            "Check the base of rice plants for hopper populations, "
            "yellowing and hopper burn."
        ),

        "sources": [
            {
                "name": "TNAU - Organic pest management",
                "url": "https://agritech.tnau.ac.in/org_farm/orgfarm_agripest.html"
            },
            {
                "name": "ICAR-NRIIPM - Rice IPM modules",
                "url": "https://www.nriipm.res.in/ipmmodules.aspx"
            }
        ]
    },


    "white backed plant hopper": {
        "status": "verified",
        "common_name": "White-backed Planthopper",

        "symptoms": [
            "Planthoppers occur around the lower portions of rice plants.",
            "Feeding can cause yellowing and weakening of plants.",
            "Heavy infestation may cause patches of drying."
        ],

        "affected_crops": ["Rice"],

        "damage": (
            "Nymphs and adults suck plant sap. Heavy populations "
            "can weaken rice plants and cause crop damage."
        ),

        "management": {
            "cultural": [
                "Monitor hopper populations near the plant base.",
                "Avoid excessive nitrogen application.",
                "Maintain suitable plant spacing."
            ],

            "biological": [
                "Conserve natural predators and parasitoids.",
                "Avoid unnecessary broad-spectrum pesticide applications."
            ],

            "chemical": [
                "Use chemical intervention only when the locally "
                "recommended economic threshold is crossed.",
                "Select only currently registered products approved "
                "for this pest and rice crop."
            ]
        },

        "prevention": [
            "Maintain balanced fertilizer application.",
            "Monitor the crop regularly.",
            "Protect natural enemies."
        ],

        "follow_up": (
            "Inspect the plant base and monitor hopper numbers "
            "and any new patches of crop damage."
        ),

        "sources": [
            {
                "name": "TNAU - Organic pest management",
                "url": "https://agritech.tnau.ac.in/org_farm/orgfarm_agripest.html"
            },
            {
                "name": "NIPHM - Integrated Pest Management Package for Rice",
                "url": "https://www.niphm.gov.in/IPMPackages/Rice.pdf"
            }
        ]
    },


    "rice gall midge": {
        "status": "verified",
        "common_name": "Rice Gall Midge",

        "symptoms": [
            "Affected tillers develop characteristic tubular galls.",
            "Galls resemble silver shoots or onion leaves.",
            "Affected tillers may fail to produce normal panicles."
        ],

        "affected_crops": ["Rice"],

        "damage": (
            "The maggot attacks the growing point and causes gall "
            "formation, preventing normal tiller development."
        ),

        "management": {
            "cultural": [
                "Use locally recommended resistant varieties where available.",
                "Remove alternate weed hosts where appropriate.",
                "Maintain field sanitation.",
                "Follow locally recommended planting schedules."
            ],

            "biological": [
                "Conserve naturally occurring parasitoids and predators."
            ],

            "chemical": [
                "Do not apply insecticides solely from an image prediction.",
                "Use only currently registered products approved "
                "for rice gall midge in the relevant region."
            ]
        },

        "prevention": [
            "Monitor fields for silver shoots.",
            "Use locally recommended resistant varieties.",
            "Maintain field sanitation."
        ],

        "follow_up": (
            "Inspect new tillers for silver shoots and monitor "
            "the proportion of affected hills."
        ),

        "sources": [
            {
                "name": "TNAU - Paddy pest management",
                "url": "https://www.agritech.tnau.ac.in/govt_schemes_services/aas/paddy.html"
            },
            {
                "name": "NIPHM - Integrated Pest Management Package for Rice",
                "url": "https://www.niphm.gov.in/IPMPackages/Rice.pdf"
            }
        ]
    }

}


# Validate all four pest names before modifying the database
missing_pests = [
    pest_name
    for pest_name in verified_records
    if pest_name not in data
]

if missing_pests:
    raise ValueError(
        "Pest class(es) not found in database: "
        + ", ".join(missing_pests)
    )


# Update only the four verified records
for pest_name, recommendation in verified_records.items():

    # Treatment timeline
    recommendation["treatment_plan"] = {
        "immediate_action": [],
        "short_term_action": [],
        "long_term_action": []
    }

    # Product recommendations
    recommendation["products"] = []

    # Estimated cost in Indian Rupees
    recommendation["estimated_cost"] = {
        "minimum": None,
        "maximum": None,
        "currency": "INR"
    }

    # Inspection and severity details
    recommendation["inspection_schedule"] = []

    recommendation["severity_guidance"] = []

    # Verification date
    recommendation["last_verified"] = None

    # Replace only the corresponding pest record
    data[pest_name] = recommendation


# Create backup before saving
shutil.copy2(FILE_PATH, BACKUP_PATH)


# Save updated database
with open(FILE_PATH, "w", encoding="utf-8") as file:
    json.dump(
        data,
        file,
        indent=4,
        ensure_ascii=False
    )


# Verify saved database
with open(FILE_PATH, "r", encoding="utf-8") as file:
    saved_data = json.load(file)


required_fields = [
    "treatment_plan",
    "products",
    "estimated_cost",
    "inspection_schedule",
    "severity_guidance",
    "last_verified"
]


for pest_name in verified_records:

    missing_fields = [
        field
        for field in required_fields
        if field not in saved_data[pest_name]
    ]

    if missing_fields:
        raise RuntimeError(
            f"Missing fields for {pest_name}: {missing_fields}"
        )


# Final output
print("\nPest recommendations updated successfully!")

print("Total pest classes:", len(saved_data))

print("Verified records updated:", len(verified_records))

print("Backup created:", BACKUP_PATH.name)

for pest_name in verified_records:
    print(
        f"Verified: {pest_name} - "
        "new fields present"
    )
