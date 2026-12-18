
import json
import re
from copy import deepcopy
from pathlib import Path


# --------------------------------------------------
# FILE CONFIGURATION
# --------------------------------------------------

DEFAULT_DB = Path(__file__).parent / "data" / "recommendations.json"


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def normalize_label(label):
    """
    Normalize disease names so differences in
    underscores, spaces and letter casing do not
    prevent a database match.
    """
    label = str(label).replace("_", " ")
    return re.sub(r"\s+", " ", label).strip().casefold()


def validate_confidence(confidence):
    """
    Accept either:
    - Fractional scores: 0.0 to 1.0
    - Percentage scores: 0.0 to 100.0

    Returns the original value and normalized percentage.
    """
    if confidence is None:
        return True, None, None

    if isinstance(confidence, bool):
        return False, confidence, None

    try:
        score = float(confidence)
    except (TypeError, ValueError):
        return False, confidence, None

    if not 0 <= score <= 100:
        return False, confidence, None

    percentage = score * 100 if score <= 1 else score

    return True, confidence, round(percentage, 2)


# --------------------------------------------------
# TREATMENT SCHEDULE BUILDER
# --------------------------------------------------

def build_treatment_schedule(record, is_healthy=False):
    """
    Build a structured monitoring schedule using only
    information already present in the disease database.

    No pesticide dose, spray interval or treatment
    duration is invented.
    """

    management = record.get("management", {})

    if not isinstance(management, dict):
        management = {}

    immediate_steps = management.get("immediate_steps", [])
    prevention_steps = management.get("prevention", [])
    follow_up = record.get("follow_up", "")

    if not isinstance(immediate_steps, list):
        immediate_steps = []

    if not isinstance(prevention_steps, list):
        prevention_steps = []

    immediate_steps = [
        str(step).strip()
        for step in immediate_steps
        if str(step).strip()
    ]

    prevention_steps = [
        str(step).strip()
        for step in prevention_steps
        if str(step).strip()
    ]

    stages = []

    if is_healthy:

        stages.append({
            "stage": "Routine monitoring",
            "timing": "During regular crop inspection",
            "actions": immediate_steps,
        })

        stages.append({
            "stage": "Continued prevention",
            "timing": "Ongoing",
            "actions": prevention_steps,
        })

        if follow_up:
            stages.append({
                "stage": "Next inspection",
                "timing": "As indicated by the database guidance",
                "actions": [str(follow_up)],
            })

        return {
            "available": bool(stages),
            "title": "Routine Plant Health Monitoring",
            "schedule_type": "monitoring_only",
            "stages": stages,
            "note": (
                "The classifier did not indicate a disease. "
                "Continue routine monitoring and avoid unnecessary "
                "chemical treatment."
            ),
        }

    # Disease monitoring schedule

    if immediate_steps:
        stages.append({
            "stage": "Immediate action",
            "timing": "Initial assessment",
            "actions": immediate_steps,
        })

    if follow_up:
        stages.append({
            "stage": "Follow-up monitoring",
            "timing": "Follow the timing stated in the database guidance",
            "actions": [str(follow_up)],
        })

    if prevention_steps:
        stages.append({
            "stage": "Ongoing prevention",
            "timing": "Ongoing crop management",
            "actions": prevention_steps,
        })

    return {
        "available": bool(stages),
        "title": "Treatment and Monitoring Schedule",
        "schedule_type": "database_guided",
        "stages": stages,
        "note": (
            "This schedule is based on the available disease "
            "recommendation database. It does not prescribe pesticide "
            "doses, spray intervals, re-entry intervals or harvest "
            "waiting periods. Follow the current approved product "
            "label and local agricultural guidance."
        ),
    }


# --------------------------------------------------
# DISEASE RECOMMENDATION ENGINE
# --------------------------------------------------

class RecommendationEngine:

    def __init__(self, database_path=DEFAULT_DB):

        self.database_path = Path(database_path)

        if not self.database_path.exists():
            raise FileNotFoundError(
                f"Recommendation database not found: "
                f"{self.database_path}"
            )

        with open(
            self.database_path,
            "r",
            encoding="utf-8"
        ) as file:
            self.database = json.load(file)

        if not isinstance(self.database, dict):
            raise ValueError(
                "Disease recommendation database must be a JSON object."
            )

        self.records = self.database.get("records", {})

        if not isinstance(self.records, dict):
            raise ValueError(
                "The 'records' section must be a JSON object."
            )

        self.global_safety = self.database.get(
            "global_safety", {}
        )

        # Create normalized disease-name lookup.
        self.record_lookup = {}

        for disease_name in self.records:

            normalized_name = normalize_label(disease_name)

            if normalized_name in self.record_lookup:
                raise ValueError(
                    f"Duplicate normalized disease name: {disease_name}"
                )

            self.record_lookup[normalized_name] = disease_name

        print(
            "Disease Recommendation Engine loaded: "
            f"{len(self.records)} records"
        )

    # --------------------------------------------------
    # GET RECOMMENDATION
    # --------------------------------------------------

    def get_recommendation(
        self,
        predicted_class: str,
        confidence=None
    ):

        if not isinstance(predicted_class, str):
            predicted_class = str(predicted_class)

        label = predicted_class.strip()
        normalized_label = normalize_label(label)

        # Find matching database record.
        database_key = self.record_lookup.get(normalized_label)

        if database_key is None:

            return {
                "found": False,
                "status": "not_found",
                "requested_class": label,
                "treatment_schedule": {
                    "available": False,
                    "stages": [],
                    "note": (
                        "No disease recommendation record is available "
                        "to generate a schedule."
                    )
                },
                "message": (
                    "No recommendation record exists for this class. "
                    "Please consult a local agricultural expert."
                )
            }

        # Copy the record to avoid modifying the original database.
        record = deepcopy(self.records[database_key])

        # Validate model score.
        score_valid, original_score, score_percent = (
            validate_confidence(confidence)
        )

        # Identify healthy records.
        condition_type = record.get(
            "condition_type", "Unknown"
        )

        is_healthy = "healthy" in condition_type.casefold()

        if is_healthy:
            status = "healthy"
        else:
            status = "verified"

        # Prepare backward-compatible recommendation output.
        result = {
            "found": True,
            "status": status,
            "disease_name": database_key,
            "crop": record.get("crop", "Not specified"),
            "condition_type": condition_type,
            "likely_cause": record.get(
                "likely_cause", "Not specified"
            ),
            "symptoms": record.get("symptoms", []),
            "management": record.get("management", {}),
            "follow_up": record.get("follow_up", ""),
            "cost_estimate": record.get(
                "cost_estimate",
                {
                    "status": "not_available",
                    "message": (
                        "Verified local cost information is unavailable."
                    )
                }
            ),
            "limitations": record.get("limitations", ""),
            "safety_disclaimer": self.global_safety.get(
                "disclaimer", ""
            ),
            "chemical_safety": self.global_safety.get(
                "chemical_use", ""
            ),
            "confidence": original_score,
            "confidence_percent": score_percent,
            "confidence_note": (
                "The model score is not a calibrated probability "
                "of disease. Treat this result as a screening aid "
                "and verify symptoms before taking action."
            ) if confidence is not None else None,
            "cost_note": self.global_safety.get("costs", ""),
            "follow_up_note": self.global_safety.get(
                "follow_up", ""
            )
        }

        # Invalid score: do not provide an actionable schedule.
        if not score_valid:

            result["status"] = "invalid_prediction_score"

            result["treatment_schedule"] = {
                "available": False,
                "stages": [],
                "note": (
                    "A valid prediction score is required before "
                    "generating a disease-specific schedule."
                )
            }

            result["message"] = (
                "The model prediction score is invalid. "
                "Please run the prediction again."
            )

            return result

        # Healthy result.
        if is_healthy:

            result["treatment_schedule"] = (
                build_treatment_schedule(
                    record,
                    is_healthy=True
                )
            )

            result["message"] = (
                "No disease was indicated by the image classifier. "
                "Continue routine crop monitoring and avoid "
                "unnecessary treatment."
            )

            return result

        # Valid disease recommendation.
        result["treatment_schedule"] = (
            build_treatment_schedule(
                record,
                is_healthy=False
            )
        )

        result["message"] = (
            "A recommendation record was found. "
            "Confirm the disease symptoms and local crop conditions "
            "before following any treatment advice."
        )

        return result

    # --------------------------------------------------
    # LIST ALL DISEASE CLASSES
    # --------------------------------------------------

    def list_classes(self):

        return sorted(self.records.keys())

    # --------------------------------------------------
    # GET ALL RECOMMENDATIONS
    # --------------------------------------------------

    def get_all_recommendations(self):

        return deepcopy(self.records)

    # --------------------------------------------------
    # GET RECOMMENDATION STATISTICS
    # --------------------------------------------------

    def get_statistics(self):

        total = len(self.records)

        healthy = sum(
            1
            for record in self.records.values()
            if "healthy" in record.get(
                "condition_type", ""
            ).casefold()
        )

        disease_records = total - healthy

        return {
            "total_records": total,
            "disease_records": disease_records,
            "healthy_records": healthy
        }
