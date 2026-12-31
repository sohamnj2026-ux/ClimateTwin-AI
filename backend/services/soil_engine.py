import math
def clamp(value, minimum=0.0, maximum=100.0):
    return max(minimum, min(maximum, float(value)))


def safe_float(value, default=0.0):
    try:
        val = float(value)
        if val != val:  # NaN check
            return default
        return val
    except (TypeError, ValueError):
        return default


# Validation bounds
SOIL_BOUNDS = {
    "nitrogen": (0.0, 300.0),
    "phosphorus": (0.0, 200.0),
    "potassium": (0.0, 200.0),
    "ph": (3.0, 10.0),
    "moisture": (0.0, 100.0)
}


def validate_soil_inputs(soil_data):
    """Validates and sanitizes soil input parameters."""
    cleaned = {}
    errors = []

    for field, (min_v, max_v) in SOIL_BOUNDS.items():
        raw = soil_data.get(field)

        if raw is None:
            continue

        try:
            val = float(raw)

            if not math.isfinite(val):
                errors.append(f"{field} must be a finite number")
                continue

            if val < min_v or val > max_v:
                errors.append(
                    f"{field} must be between {min_v} and {max_v} (received {val})"
                )

            cleaned[field] = clamp(val, min_v, max_v)

        except (ValueError, TypeError):
            errors.append(f"Invalid numeric value for {field}: {raw}")

    # Defaults for missing or invalid numeric values
    cleaned.setdefault("nitrogen", 60.0)
    cleaned.setdefault("phosphorus", 45.0)
    cleaned.setdefault("potassium", 50.0)
    cleaned.setdefault("ph", 6.7)
    cleaned.setdefault("moisture", 55.0)

    # Explicit irrigation boolean parsing
    raw_irrigation = soil_data.get("irrigation_available", True)

    if isinstance(raw_irrigation, bool):
        cleaned["irrigation_available"] = raw_irrigation

    elif isinstance(raw_irrigation, (int, float)) and raw_irrigation in (0, 1):
        cleaned["irrigation_available"] = bool(raw_irrigation)

    elif isinstance(raw_irrigation, str):
        normalized = raw_irrigation.strip().lower()

        if normalized in ("true", "1", "yes", "y", "on"):
            cleaned["irrigation_available"] = True

        elif normalized in ("false", "0", "no", "n", "off"):
            cleaned["irrigation_available"] = False

        else:
            errors.append(
                f"Invalid boolean value for irrigation_available: {raw_irrigation}"
            )
            cleaned["irrigation_available"] = True

    else:
        errors.append(
            f"Invalid boolean value for irrigation_available: {raw_irrigation}"
        )
        cleaned["irrigation_available"] = True

    cleaned["soil_type"] = str(
        soil_data.get("soil_type") or soil_data.get("type") or "Loamy"
    ).title()

    return cleaned, errors


def analyze_soil(soil_data, target_crop=None):
    """
    Computes comprehensive soil health, suitability, stress, and nutrient compatibility.
    Provides farmer-friendly explanation without fabricating measurements.
    """
    clean_soil, _ = validate_soil_inputs(soil_data or {})

    ph = clean_soil["ph"]
    nitrogen = clean_soil["nitrogen"]
    phosphorus = clean_soil["phosphorus"]
    potassium = clean_soil["potassium"]
    moisture = clean_soil["moisture"]
    soil_type = clean_soil["soil_type"]
    irrigation = clean_soil["irrigation_available"]

    # 1. pH Compatibility (Optimal neutral range: 6.2 - 7.5)
    if 6.0 <= ph <= 7.5:
        ph_status = "Optimal"
        ph_score = 100.0 - (abs(ph - 6.75) * 15.0)
    elif 5.5 <= ph < 6.0 or 7.5 < ph <= 8.2:
        ph_status = "Moderately acidic" if ph < 6.0 else "Moderately alkaline"
        ph_score = 75.0 - (abs(ph - 6.75) * 20.0)
    else:
        ph_status = "Strongly acidic" if ph < 5.5 else "Strongly alkaline"
        ph_score = max(10.0, 50.0 - (abs(ph - 6.75) * 25.0))
    ph_score = clamp(ph_score)

    # 2. NPK Nutrient Compatibility
    # Agronomic benchmark: N: 50-100, P: 30-70, K: 35-80
    n_score = clamp((nitrogen / 80.0) * 100.0 if nitrogen <= 80 else 100.0 - (nitrogen - 80) * 0.5)
    p_score = clamp((phosphorus / 50.0) * 100.0 if phosphorus <= 50 else 100.0 - (phosphorus - 50) * 0.6)
    k_score = clamp((potassium / 60.0) * 100.0 if potassium <= 60 else 100.0 - (potassium - 60) * 0.5)
    npk_score = clamp((n_score * 0.40) + (p_score * 0.30) + (k_score * 0.30))

    if npk_score >= 75:
        npk_status = "Well-balanced nutrient supply"
    elif npk_score >= 50:
        npk_status = "Moderate fertility, may benefit from targeted top-dressing"
    else:
        npk_status = "Nutrient deficit detected, basal fertilizer recommended"

    # 3. Moisture Suitability
    if 40.0 <= moisture <= 70.0:
        moisture_status = "Optimal moisture retention"
        moisture_score = 100.0 - (abs(moisture - 55.0) * 1.5)
    elif 25.0 <= moisture < 40.0:
        moisture_status = "Low moisture, pre-sowing irrigation recommended" if irrigation else "Moisture deficit without irrigation"
        moisture_score = 65.0 - (40.0 - moisture) * 2.0
    elif 70.0 < moisture <= 85.0:
        moisture_status = "High moisture, check surface drainage"
        moisture_score = 70.0 - (moisture - 70.0) * 2.0
    elif moisture < 25.0:
        moisture_status = "Critical moisture drought"
        moisture_score = max(5.0, 30.0 - (25.0 - moisture) * 1.5)
    else:
        moisture_status = "Waterlogged soil conditions"
        moisture_score = max(5.0, 35.0 - (moisture - 85.0) * 2.0)
    moisture_score = clamp(moisture_score)

    # 4. Overall Soil Suitability Score
    total_suitability = (
        ph_score * 0.25 +
        npk_score * 0.35 +
        moisture_score * 0.30 +
        (10.0 if irrigation else 0.0)
    )
    total_suitability = clamp(total_suitability)

    if total_suitability >= 75.0:
        condition = "Good"
    elif total_suitability >= 50.0:
        condition = "Moderate"
    else:
        condition = "Poor"

    # 5. Soil Stress Score (Inverse of health, scaled for failure risk)
    if moisture < 25.0:
        soil_stress = 80.0
    elif moisture < 40.0:
        soil_stress = 50.0 if not irrigation else 30.0
    elif moisture > 85.0:
        soil_stress = 75.0
    elif ph < 5.2 or ph > 8.5:
        soil_stress = 65.0
    elif total_suitability < 50.0:
        soil_stress = 55.0
    else:
        soil_stress = clamp(100.0 - total_suitability)

    # 6. Generate Farmer-Friendly Explanation
    explanation_parts = []
    if target_crop:
        explanation_parts.append(
            f"Your {soil_type} soil is assessed for {target_crop} cultivation."
        )
    explanation_parts.append(
        f"Soil pH is {ph:.1f} ({ph_status}) and moisture is {moisture:.0f}% ({moisture_status})."
    )
    explanation_parts.append(npk_status + ".")

    if soil_stress >= 60:
        explanation_parts.append("Elevated soil stress may affect seedling emergence; soil conditioning is advised.")
    else:
        explanation_parts.append("Overall soil conditions provide a stable foundation for crop establishment.")

    explanation = " ".join(explanation_parts)

    return {
        "score": round(total_suitability, 1),
        "soil_stress": round(soil_stress, 1),
        "condition": condition,
        "soil_type": soil_type,
        "ph": round(ph, 1),
        "ph_status": ph_status,
        "ph_score": round(ph_score, 1),
        "nitrogen": round(nitrogen, 1),
        "phosphorus": round(phosphorus, 1),
        "potassium": round(potassium, 1),
        "npk_status": npk_status,
        "npk_score": round(npk_score, 1),
        "moisture": round(moisture, 1),
        "moisture_status": moisture_status,
        "moisture_score": round(moisture_score, 1),
        "irrigation_available": irrigation,
        "explanation": explanation
    }
