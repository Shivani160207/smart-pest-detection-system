
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FILE_PATH = BASE_DIR / "data" / "pest_recommendations.json"

with open(FILE_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

verified_count = 0
needs_research_count = 0

for pest_name, record in data.items():

    if record.get("status") == "verified":
        verified_count += 1

    elif record.get("status") == "needs_research":
        needs_research_count += 1

    print(f"\nPest: {pest_name}")
    print("Status:", record.get("status"))
    print("Treatment plan:", record.get("treatment_plan"))
    print("Products:", record.get("products"))
    print("Estimated cost:", record.get("estimated_cost"))

print("\nDATABASE SUMMARY")
print("Total pests:", len(data))
print("Verified:", verified_count)
print("Needs research:", needs_research_count)
