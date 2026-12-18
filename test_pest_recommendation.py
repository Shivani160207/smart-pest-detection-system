
from pest_recommendation_engine import PestRecommendationEngine


engine = PestRecommendationEngine()


test_cases = [
    ("rice leaf roller", "Rice"),
    ("rice leaf roller", "Wheat"),
    ("brown plant hopper", "Rice"),
    ("brown plant hopper", "Cotton"),
    ("Lycorma delicatula", "Mango"),
    ("unknown pest", "Rice")
]


for pest, crop in test_cases:

    result = engine.get_recommendation(pest, crop)

    print("\n--------------------------------")
    print("Pest:", pest)
    print("Crop:", crop)
    print("Status:", result["status"])
    print("Crop Match:", result["crop_match"])
    print("Message:", result["message"])


print("\nDATABASE STATISTICS")
print(engine.get_statistics())
