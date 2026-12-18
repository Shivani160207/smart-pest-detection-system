
from pest_recommendation_engine import PestRecommendationEngine

engine = PestRecommendationEngine()

test_cases = [
    ("rice leaf roller", "Rice"),
    ("rice leaf roller", "Wheat"),
    ("brown plant hopper", "Rice"),
    ("brown plant hopper", "Cotton"),
    ("Lycorma delicatula", "Mango"),
    ("rice leaf roller", "Other")
]

for pest, crop in test_cases:

    result = engine.get_recommendation(pest, crop)

    print("\n" + "=" * 45)

    print("Pest:", pest)
    print("Selected crop:", crop)
    print("Status:", result["status"])
    print("Message:", result.get("message", "Recommendation available"))
