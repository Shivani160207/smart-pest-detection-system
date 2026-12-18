# Add near the top of your existing app.py
import app
from recommendation_engine import RecommendationEngine
from flask import jsonify

recommendation_engine = RecommendationEngine()

# After your existing prediction:
# predicted_class, confidence = predict_disease(image_path)
# recommendation = recommendation_engine.get_recommendation(
#     predicted_class, confidence
# )
# return render_template(
#     "result.html",
#     prediction=predicted_class,
#     confidence=confidence,
#     recommendation=recommendation
# )

# Optional API endpoint:
@app.route("/api/recommendation/<path:predicted_class>")
def api_recommendation(predicted_class):
    result = recommendation_engine.get_recommendation(predicted_class)
    return jsonify(result), (200 if result["found"] else 404)
