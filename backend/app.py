from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import math
import time
import joblib
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from google import genai
from google.genai import types

import database
from database import init_db, get_session
import models
from services.weather_service import get_weather, resolve_coordinates
from services.climate_engine import (
    analyze_climate_variability,
    calculate_crop_failure_risk,
    adjust_crop_for_climate_stress,
    get_regional_reference_normal,
    CROP_STRESS_PROFILES
)
from services.soil_engine import analyze_soil, validate_soil_inputs

load_dotenv()

app = Flask(__name__)
frontend_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if origin.strip()
]
CORS(app, resources={r"/api/*": {"origins": frontend_origins}})

app.config["JSON_SORT_KEYS"] = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Initialize Database
try:
    init_db()
except Exception as db_err:
    print(f"Database init warning: {db_err}")


# Load ML Model
MODEL_PATH = os.path.join(
    BASE_DIR,
    "..",
    "ml",
    "saved_models",
    "crop_recommendation_model.pkl"
)

MODEL_METADATA_PATH = os.path.join(
    BASE_DIR,
    "..",
    "ml",
    "saved_models_v2",
    "model_metadata.json"
)

FEATURES = [
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "ph",
    "rainfall"
]

crop_model = None
model_error = None
model_metadata = None

try:
    crop_model = joblib.load(MODEL_PATH)
except Exception as error:
    model_error = str(error)
    print(f"Warning: ML model load error: {error}")

# Load independently saved model evaluation metadata
try:
    if os.path.exists(MODEL_METADATA_PATH):
        import json

        with open(MODEL_METADATA_PATH, "r", encoding="utf-8") as metadata_file:
            model_metadata = json.load(metadata_file)

        print("ML model evaluation metadata loaded successfully.")
    else:
        print("Warning: ML model metadata file not found.")

except Exception as error:
    model_metadata = None
    print(f"Warning: ML metadata load error: {error}")


# Gemini Client
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
GEMINI_FALLBACK_MODEL = "gemini-3.5-flash-lite"
gemini_client = None

if GEMINI_API_KEY:
    try:
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as err:
        gemini_client = None
        print(f"Warning: Gemini client init error: {err}")



def generate_gemini_response(contents):
    if gemini_client is None:
        raise RuntimeError("Gemini API is not configured.")

    models_to_try = list(dict.fromkeys([
        GEMINI_MODEL,
        GEMINI_FALLBACK_MODEL
    ]))

    errors = []

    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = gemini_client.models.generate_content(
                    model=model_name,
                    contents=contents
                )

                if response and response.text:
                    return response.text, model_name

                errors.append(
                    f"{model_name}: Gemini returned an empty response."
                )

            except Exception as error:
                error_text = str(error).lower()

                quota_error = (
                    "429" in error_text
                    or "resource_exhausted" in error_text
                    or "quota exceeded" in error_text
                    or "rate limit" in error_text
                )

                temporary_error = (
                    "503" in error_text
                    or "unavailable" in error_text
                    or "high demand" in error_text
                    or "overloaded" in error_text
                    or "temporarily" in error_text
                    or "deadline" in error_text
                )

                errors.append(f"{model_name}: {error}")

                if quota_error:
                    print(
                        f"Gemini quota/rate limit reached for "
                        f"{model_name}. Trying fallback if available."
                    )
                    break

                if temporary_error:
                    if attempt < 2:
                        time.sleep(2 ** attempt)
                        continue

                    print(
                        f"{model_name} unavailable after retries. "
                        "Trying next model."
                    )
                    break

                raise

    details = " | ".join(errors[-4:])

    raise RuntimeError(
        "All configured Gemini models failed or exceeded quota. "
        f"Please check your Gemini API quota and billing. Details: {details}"
    )



# 10 Primary Supported Crops with Agronomic Profiles
CROP_DATABASE = {
    "Rice": {
        "temperature": (20, 35),
        "rainfall": (1000, 2500),
        "soil_ph": (5.5, 7.0),
        "moisture": (50, 90),
        "soil_types": ["Clay", "Loamy", "Alluvial"],
        "water_need": "High",
        "duration": 120,
        "season": ["Kharif"]
    },
    "Wheat": {
        "temperature": (10, 25),
        "rainfall": (400, 1000),
        "soil_ph": (6.0, 7.5),
        "moisture": (30, 65),
        "soil_types": ["Loamy", "Alluvial", "Clay"],
        "water_need": "Medium",
        "duration": 120,
        "season": ["Rabi"]
    },
    "Maize": {
        "temperature": (18, 32),
        "rainfall": (500, 1200),
        "soil_ph": (5.5, 7.5),
        "moisture": (35, 70),
        "soil_types": ["Loamy", "Alluvial", "Sandy"],
        "water_need": "Medium",
        "duration": 100,
        "season": ["Kharif", "Rabi"]
    },
    "Bajra": {
        "temperature": (25, 35),
        "rainfall": (250, 700),
        "soil_ph": (5.5, 7.5),
        "moisture": (20, 55),
        "soil_types": ["Sandy", "Loamy"],
        "water_need": "Low",
        "duration": 90,
        "season": ["Kharif"]
    },
    "Jowar": {
        "temperature": (25, 32),
        "rainfall": (400, 1000),
        "soil_ph": (6.0, 8.0),
        "moisture": (25, 60),
        "soil_types": ["Loamy", "Clay", "Black"],
        "water_need": "Low",
        "duration": 110,
        "season": ["Kharif", "Rabi"]
    },
    "Cotton": {
        "temperature": (21, 35),
        "rainfall": (500, 1200),
        "soil_ph": (5.5, 8.0),
        "moisture": (35, 70),
        "soil_types": ["Black", "Loamy"],
        "water_need": "Medium",
        "duration": 180,
        "season": ["Kharif"]
    },
    "Soybean": {
        "temperature": (20, 30),
        "rainfall": (600, 1200),
        "soil_ph": (6.0, 7.5),
        "moisture": (40, 75),
        "soil_types": ["Loamy", "Black"],
        "water_need": "Medium",
        "duration": 100,
        "season": ["Kharif"]
    },
    "Groundnut": {
        "temperature": (21, 30),
        "rainfall": (500, 1000),
        "soil_ph": (5.5, 7.0),
        "moisture": (30, 65),
        "soil_types": ["Sandy", "Loamy"],
        "water_need": "Medium",
        "duration": 110,
        "season": ["Kharif"]
    },
    "Chickpea": {
        "temperature": (15, 30),
        "rainfall": (350, 800),
        "soil_ph": (6.0, 8.0),
        "moisture": (25, 60),
        "soil_types": ["Loamy", "Black", "Alluvial"],
        "water_need": "Low",
        "duration": 110,
        "season": ["Rabi"]
    },
    "Pigeon Pea": {
        "temperature": (20, 35),
        "rainfall": (600, 1000),
        "soil_ph": (5.5, 8.0),
        "moisture": (30, 65),
        "soil_types": ["Loamy", "Black", "Alluvial"],
        "water_need": "Low",
        "duration": 150,
        "season": ["Kharif"]
    },
        "Watermelon": {
        "temperature": (22, 35),
        "rainfall": (400, 800),
        "soil_ph": (6.0, 7.5),
        "moisture": (30, 60),
        "soil_types": ["Sandy", "Loamy", "Alluvial"],
        "water_need": "High",
        "duration": 90,
        "season": ["Zaid"],
        "irrigation_required": True
    },
    "Muskmelon": {
        "temperature": (20, 35),
        "rainfall": (300, 600),
        "soil_ph": (6.0, 7.5),
        "moisture": (30, 60),
        "soil_types": ["Sandy", "Loamy", "Alluvial"],
        "water_need": "Medium",
        "duration": 90,
        "season": ["Zaid"],
        "irrigation_required": True
    },
    "Cucumber": {
        "temperature": (20, 32),
        "rainfall": (400, 800),
        "soil_ph": (5.5, 7.0),
        "moisture": (40, 70),
        "soil_types": ["Sandy", "Loamy", "Alluvial"],
        "water_need": "High",
        "duration": 60,
        "season": ["Zaid"],
        "irrigation_required": True
    },
    "Mungbean": {
        "temperature": (25, 35),
        "rainfall": (300, 600),
        "soil_ph": (6.0, 7.5),
        "moisture": (30, 60),
        "soil_types": ["Loamy", "Sandy", "Alluvial"],
        "water_need": "Medium",
        "duration": 65,
        "season": ["Zaid"],
        "irrigation_required": True
    }
}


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

def validate_api_soil(soil_input):
    """Validate soil data received from API requests."""
    if not isinstance(soil_input, dict):
        return None, ["Soil input must be a JSON object."]

    cleaned, errors = validate_soil_inputs(soil_input)

    if errors:
        return None, errors

    return cleaned, []


def soil_validation_error(errors):
    """Return a consistent HTTP 400 response for invalid soil inputs."""
    return jsonify({
        "success": False,
        "error": "; ".join(errors)
    }), 400

def range_score(value, minimum, maximum):
    if minimum <= value <= maximum:
        return 100.0
    distance = min(abs(value - minimum), abs(value - maximum))
    width = max(maximum - minimum, 1.0)
    score = 100.0 - ((distance / width) * 100.0)
    return clamp(score)



def calculate_crop_suitability(crop_name, climate, soil, season):
    crop = CROP_DATABASE.get(crop_name, CROP_DATABASE["Bajra"])

    temperature = safe_float(climate.get("temperature"), 28.0)
    moisture = safe_float(soil.get("moisture"), 50.0)
    ph = safe_float(soil.get("ph"), 6.5)
    soil_type = str(
        soil.get("soil_type") or soil.get("type") or "Loamy"
    ).title()

    temp_score = range_score(
        temperature,
        crop["temperature"][0],
        crop["temperature"][1]
    )
    moist_score = range_score(
        moisture,
        crop["moisture"][0],
        crop["moisture"][1]
    )
    ph_score = range_score(
        ph,
        crop["soil_ph"][0],
        crop["soil_ph"][1]
    )

    npk_score = clamp(safe_float(soil.get("npk_score"), 70.0))
    soil_type_score = (
        100.0 if soil_type in crop["soil_types"] else 50.0
    )
    season_score = 100.0 if season in crop["season"] else 40.0

    # Redistribute the former rainfall weight proportionally.
    # The resulting weights total 100% without treating a
    # seven-day forecast as a full-season rainfall estimate.
    climate_component = (
        (temp_score * (1.0 / 3.0)) +
        (season_score * (2.0 / 15.0))
    )

    soil_component = (
        (moist_score * (2.0 / 15.0)) +
        (ph_score * (2.0 / 15.0)) +
        (npk_score * 0.20) +
        (soil_type_score * (1.0 / 15.0))
    )

    total_score = clamp(climate_component + soil_component)

    reasons = []

    if temp_score >= 75:
        reasons.append("Temperature aligns with optimal growth")
    else:
        reasons.append("Temperature approaches crop stress limit")

    reasons.append(
        "Seasonal rainfall suitability is assessed separately "
        "from the short-term weather forecast"
    )

    if ph_score >= 75:
        reasons.append("Soil pH supports nutrient uptake")

    if npk_score >= 75:
        reasons.append("Soil NPK fertility is supportive")
    elif npk_score < 50:
        reasons.append(
            "Soil NPK balance may need targeted nutrient management"
        )

    return {
        "crop": crop_name,
        "score": round(total_score, 1),
        "temperature_score": round(temp_score, 1),
        "rainfall_score": None,
        "soil_moisture_score": round(moist_score, 1),
        "ph_score": round(ph_score, 1),
        "npk_score": round(npk_score, 1),
        "soil_type_score": round(soil_type_score, 1),
        "season_score": round(season_score, 1),
        "duration_days": crop["duration"],
        "water_need": crop["water_need"],
        "reasons": reasons
    }



def predict_ml_crop(climate, soil):
    if crop_model is None:
        return {
            "prediction": None,
            "confidence": None,
            "top_predictions": [],
            "input": {},
            "model": "Random Forest",
            "model_status": "unavailable"
        }

    values = {
        "N": safe_float(soil.get("nitrogen"), 60.0),
        "P": safe_float(soil.get("phosphorus"), 45.0),
        "K": safe_float(soil.get("potassium"), 50.0),
        "temperature": safe_float(climate.get("temperature"), 28.0),
        "humidity": safe_float(climate.get("humidity"), 65.0),
        "ph": safe_float(soil.get("ph"), 6.7),
        "rainfall": safe_float(climate.get("rainfall"), 100.0)
    }

    input_data = pd.DataFrame([values], columns=FEATURES)

    prediction = crop_model.predict(input_data)[0]
    probabilities = crop_model.predict_proba(input_data)[0]
    classes = crop_model.classes_

    ranked = sorted(zip(classes, probabilities), key=lambda item: item[1], reverse=True)
    top_predictions = []
    for c, prob in ranked[:5]:
        top_predictions.append({
            "crop": str(c),
            "probability": round(float(prob) * 100.0, 1)
        })

    confidence = float(max(probabilities)) * 100.0

    return {
        "prediction": str(prediction),
        "confidence": round(confidence, 1),
        "top_predictions": top_predictions,
        "input": values,
        "model": "Random Forest (300 estimators)",
        "model_status": "loaded"
    }


def calculate_sowing_window(crop_name, climate_anomaly):
    today = datetime.now()
    adjustment = 0

    if climate_anomaly.get("rainfall_anomaly_percent", 0) < -25:
        adjustment += 7
    elif climate_anomaly.get("rainfall_anomaly_percent", 0) > 35:
        adjustment += 5

    if climate_anomaly.get("temperature_anomaly", 0) > 2.5:
        adjustment += 3

    start_date = today + timedelta(days=adjustment)
    end_date = start_date + timedelta(days=12)

    return {
        "start": start_date.strftime("%Y-%m-%d"),
        "end": end_date.strftime("%Y-%m-%d"),
        "adjustment_days": adjustment,
        "crop": crop_name,
        "guidance": "Sowing window shifted to avoid peak climate stress." if adjustment > 0 else "Optimal seasonal window is open."
    }


def generate_action_plan(climate_anomaly, soil_analysis, recommendations):
    actions = []
    stresses = climate_anomaly.get("stress_indicators", {})
    heat = stresses.get("heat_stress", {})
    excess_rain = stresses.get("excess_rainfall", {})
    drought = stresses.get("drought", {})

    if heat.get("level") in ("High", "Severe"):
        actions.append(heat.get("description"))
    if excess_rain.get("level") in ("High", "Severe"):
        actions.append(excess_rain.get("description"))
    if drought.get("level") in ("High", "Severe"):
        actions.append(drought.get("description"))

    if soil_analysis.get("soil_stress", 0) >= 50:
        actions.append(f"Soil stress is elevated ({soil_analysis.get('soil_stress')}/100). Address moisture/pH balance before planting.")

    if recommendations and len(recommendations) > 0:
        best = recommendations[0]
        actions.append(f"Current highest resilience crop is {best['crop']} (Suitability: {best['score']}/100).")

    if not actions:
        actions.append("Conditions are currently within safe operational ranges for standard seasonal planting.")

    return actions


# Seed initial demo farm if database is empty
def ensure_seed_farm():
    try:
        session = get_session()
        if session.query(models.Farm).count() == 0:
            demo_farm = models.Farm(
                name="Green Valley Agro Farm",
                farmer_name="Ramesh Patel",
                location="Maharashtra",
                latitude=19.7515,
                longitude=75.7139,
                state="Maharashtra",
                district="Chhatrapati Sambhajinagar",
                farm_area=8.5,
                soil_type="Loamy",
                ph=6.7,
                nitrogen=65.0,
                phosphorus=48.0,
                potassium=52.0,
                soil_moisture=55.0,
                irrigation_available=True,
                current_crop="Bajra",
                current_crop_stage="Vegetative",
                season="Kharif",
                sowing_date=datetime.now().strftime("%Y-%m-%d"),
                expected_harvest_date=(datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
            )
            session.add(demo_farm)
            session.commit()
            print("Seeded initial demo farm: Green Valley Agro Farm")
        session.close()
    except Exception as err:
        print(f"Seed farm notice: {err}")


ensure_seed_farm()


# ==========================================================
# API ROUTES
# ==========================================================

@app.route("/")
def home():
    return jsonify({
        "project": "ClimateTwin AI",
        "tagline": "Don't predict the weather. Predict the agricultural decision.",
        "status": "online",
        "version": "3.3.0",
        "database": database.ACTIVE_DB_TYPE,
        "ml_model": "Random Forest (22 crops)" if crop_model is not None else "Unavailable",
        "gemini": "configured" if gemini_client is not None else "not configured"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "ClimateTwin AI API",
        "database": database.ACTIVE_DB_TYPE,
        "timestamp": datetime.now().isoformat(),
        "ml_model": "loaded" if crop_model is not None else "error",
        "model_error": model_error,
        "gemini": "configured" if gemini_client is not None else "not configured",
        "gemini_model": GEMINI_MODEL
    })


@app.route("/api/crops", methods=["GET"])
def crops():
    result = []
    for name, data in CROP_DATABASE.items():
        profile = CROP_STRESS_PROFILES.get(name, {})
        result.append({
            "crop": name,
            "temperature_range": data["temperature"],
            "rainfall_range": data["rainfall"],
            "soil_ph_range": data["soil_ph"],
            "water_need": data["water_need"],
            "duration_days": data["duration"],
            "seasons": data["season"],
            "soil_types": data["soil_types"],
            "stress_tolerance": profile
        })

    return jsonify({
        "count": len(result),
        "crops": result
    })


@app.route("/api/weather", methods=["GET"])
def weather_endpoint():
    location = request.args.get("location", "Maharashtra")
    lat = request.args.get("lat", None)
    lon = request.args.get("lon", None)

    weather = get_weather(location=location, lat=lat, lon=lon)
    anomalies = analyze_climate_variability(weather, location)

    return jsonify({
        "success": True,
        "location": location,
        "weather": weather,
        "climate_anomaly": anomalies
    })


@app.route("/api/climate", methods=["GET"])
def climate_endpoint():
    location = request.args.get("location", "Maharashtra")
    weather = get_weather(location=location)
    anomalies = analyze_climate_variability(weather, location)

    return jsonify({
        "success": True,
        "location": location,
        "weather": weather,
        "climate_anomaly": anomalies,
        "reference_normals": anomalies.get("reference_normals")
    })


@app.route("/api/climate-intelligence", methods=["GET", "POST"])
def climate_intelligence():
    """Weather-only forecast endpoint used by the Climate Intelligence page.

    GET is the primary frontend contract. POST remains supported for backwards
    compatibility with any existing clients that send the location in JSON.
    Agricultural suitability and risk calculations belong to their own pages.
    """
    data = {}
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
    location = request.args.get("location") or data.get("location") or "Maharashtra"

    weather = get_weather(location=location)

    return jsonify({
        "success": True,
        "location": location,
        "weather": weather,
        "current": weather.get("current", {}),
        "forecast": weather.get("forecast", []),
        "seven_day_rainfall": weather.get("seven_day_rainfall", 0),
        "source": weather.get("source", "unknown")
    })


@app.route("/api/ml-crop-prediction", methods=["POST"])
@app.route("/api/ml-crop-prediction", methods=["POST"])
def ml_crop_prediction():
    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "error": "Request body must be a valid JSON object."
            }), 400

        climate = data.get("climate")
        soil = data.get("soil")

        if not isinstance(climate, dict):
            return jsonify({
                "success": False,
                "error": "Climate data must be a JSON object."
            }), 400

        if not isinstance(soil, dict):
            return jsonify({
                "success": False,
                "error": "Soil data must be a JSON object."
            }), 400

        required_climate = [
            "temperature",
            "humidity",
            "rainfall"
        ]

        required_soil = [
            "nitrogen",
            "phosphorus",
            "potassium",
            "ph"
        ]

        missing = []

        for field in required_climate:
            if field not in climate or climate[field] is None:
                missing.append(f"climate.{field}")

        for field in required_soil:
            if field not in soil or soil[field] is None:
                missing.append(f"soil.{field}")

        if missing:
            return jsonify({
                "success": False,
                "error": "Missing required ML inputs.",
                "missing_fields": missing
            }), 400

        cleaned_climate = {}
        cleaned_soil = {}

        climate_bounds = {
            "temperature": (-10, 60),
            "humidity": (0, 100),
            "rainfall": (0, 5000)
        }

        soil_bounds = {
            "nitrogen": (0, 200),
            "phosphorus": (0, 200),
            "potassium": (0, 200),
            "ph": (0, 14)
        }

        for field, (minimum, maximum) in climate_bounds.items():
            try:
                value = float(climate[field])
            except (TypeError, ValueError):
                return jsonify({
                    "success": False,
                    "error": f"Invalid numeric value for climate.{field}."
                }), 400

            if not math.isfinite(value) or not minimum <= value <= maximum:
                return jsonify({
                    "success": False,
                    "error": f"climate.{field} must be between {minimum} and {maximum}."
                }), 400

            cleaned_climate[field] = value

        for field, (minimum, maximum) in soil_bounds.items():
            try:
                value = float(soil[field])
            except (TypeError, ValueError):
                return jsonify({
                    "success": False,
                    "error": f"Invalid numeric value for soil.{field}."
                }), 400

            if not math.isfinite(value) or not minimum <= value <= maximum:
                return jsonify({
                    "success": False,
                    "error": f"soil.{field} must be between {minimum} and {maximum}."
                }), 400

            cleaned_soil[field] = value

        result = predict_ml_crop(cleaned_climate, cleaned_soil)

        if result.get("model_status") != "loaded":
            return jsonify({
                "success": False,
                "error": "ML model is unavailable.",
                "prediction": result
            }), 503

        return jsonify({
            "success": True,
            "prediction": result
        })

    except Exception as error:
        app.logger.exception("ML crop prediction failed")
        return jsonify({
            "success": False,
            "error": "ML crop prediction failed."
        }), 500


@app.route("/api/soil-analysis", methods=["POST"])
def soil_analysis():
    data = request.get_json(silent=True) or {}
    soil_input = data.get("soil", data)
    target_crop = data.get("crop", "Bajra")

    cleaned_soil, errors = validate_api_soil(soil_input)

    if errors:
        return soil_validation_error(errors)

    analysis = analyze_soil(cleaned_soil, target_crop)

    return jsonify({
        "success": True,
        "soil_analysis": analysis
    })


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    location = data.get("location", "Maharashtra")
    season = data.get("season", "Kharif")
    soil_input = data.get("soil", {})

    cleaned_soil, errors = validate_api_soil(soil_input)

    if errors:
        return soil_validation_error(errors)

    weather_payload = get_weather(location=location)
    climate_anomaly = analyze_climate_variability(weather_payload, location)
    soil_result = analyze_soil(cleaned_soil)

    climate = {
        "temperature": weather_payload["current"]["temperature"],
        "normal_temperature": climate_anomaly["reference_normals"]["normal_temperature"],
        "rainfall": weather_payload["seven_day_rainfall"],
        "normal_rainfall": climate_anomaly["reference_normals"]["normal_7day_rainfall"],
        "humidity": weather_payload["current"]["humidity"]
    }

    # Evaluate 10 primary crops
    recommendations = []
    for crop_name in CROP_DATABASE:
        base_res = calculate_crop_suitability(crop_name, climate, soil_result, season)
        adj_res = adjust_crop_for_climate_stress(crop_name, base_res, climate_anomaly)

        # Risk for each crop
        crop_risk_calc = calculate_crop_failure_risk(
            climate_anomaly,
            soil_result,
            adj_res,
            weather_payload.get("forecast")
        )

        recommendations.append({
            **adj_res,
            "season_compatible": season in CROP_DATABASE[crop_name]["season"],
            "supported_seasons": CROP_DATABASE[crop_name]["season"],
            "failure_risk": crop_risk_calc["crop_failure_risk"],
            "risk_level": crop_risk_calc["risk_level"],
            "resilience": crop_risk_calc["resilience_level"],
            "resilience_score": crop_risk_calc["crop_resilience"]
        })

    # Sort descending by suitability score
    recommendations.sort(key=lambda item: (item.get("season_compatible", True), item["score"]), reverse=True)
    top_crop = recommendations[0]

    # Calculate overall risk for top crop
    risk = calculate_crop_failure_risk(
        climate_anomaly,
        soil_result,
        top_crop,
        weather_payload.get("forecast")
    )

    sowing_window = calculate_sowing_window(top_crop["crop"], climate_anomaly)
    action_plan = generate_action_plan(climate_anomaly, soil_result, recommendations)

    # ML prediction for decision-support evidence
    ml_prediction = predict_ml_crop(climate, soil_result)

    return jsonify({
        "success": True,
        "timestamp": datetime.now().isoformat(),
        "location": location,
        "weather": weather_payload,
        "climate": {
            **climate,
            "anomaly": climate_anomaly
        },
        "soil": soil_result,
        "recommendations": recommendations,
        "best_crop": top_crop,
        "ml_prediction": ml_prediction,
        "sowing_window": sowing_window,
        "risk": risk,
        "action_plan": action_plan
    })


@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    location = request.args.get("location")
    farm_id = request.args.get("farm_id")

    session = get_session()
    farm = None

    if farm_id:
        farm = session.query(models.Farm).filter_by(id=int(farm_id)).first()

    if not farm and location:
        farm = session.query(models.Farm).filter(models.Farm.location.ilike(f"%{location}%")).first()

    if not farm:
        farm = session.query(models.Farm).first()

    if farm:
        location = farm.location
        season = farm.season
        soil_input = {
            "soil_type": farm.soil_type,
            "ph": farm.ph,
            "nitrogen": farm.nitrogen,
            "phosphorus": farm.phosphorus,
            "potassium": farm.potassium,
            "moisture": farm.soil_moisture,
            "irrigation_available": farm.irrigation_available
        }
    else:
        location = location or "Maharashtra"
        season = "Kharif"
        soil_input = {
            "soil_type": "Loamy", "ph": 6.7, "nitrogen": 60.0,
            "phosphorus": 45.0, "potassium": 50.0, "moisture": 55.0,
            "irrigation_available": True
        }

    weather_payload = get_weather(location=location)
    climate_anomaly = analyze_climate_variability(weather_payload, location)
    soil_result = analyze_soil(soil_input)

    climate = {
        "temperature": weather_payload["current"]["temperature"],
        "normal_temperature": climate_anomaly["reference_normals"]["normal_temperature"],
        "rainfall": weather_payload["seven_day_rainfall"],
        "normal_rainfall": climate_anomaly["reference_normals"]["normal_7day_rainfall"],
        "humidity": weather_payload["current"]["humidity"]
    }

    # Evaluate 10 primary crops
    recommendations = []
    for crop_name in CROP_DATABASE:
        base_res = calculate_crop_suitability(crop_name, climate, soil_result, season)
        adj_res = adjust_crop_for_climate_stress(crop_name, base_res, climate_anomaly)

        crop_risk_calc = calculate_crop_failure_risk(
            climate_anomaly,
            soil_result,
            adj_res,
            weather_payload.get("forecast")
        )

        recommendations.append({
            **adj_res,
            "season_compatible": season in CROP_DATABASE[crop_name]["season"],
            "supported_seasons": CROP_DATABASE[crop_name]["season"],
            "failure_risk": crop_risk_calc["crop_failure_risk"],
            "risk_level": crop_risk_calc["risk_level"],
            "resilience": crop_risk_calc["resilience_level"],
            "resilience_score": crop_risk_calc["crop_resilience"]
        })

    recommendations.sort(key=lambda item: (item.get("season_compatible", True), item["score"]), reverse=True)
    best_crop = recommendations[0]

    risk = calculate_crop_failure_risk(
        climate_anomaly,
        soil_result,
        best_crop,
        weather_payload.get("forecast")
    )

    sowing_window = calculate_sowing_window(best_crop["crop"], climate_anomaly)
    action_plan = generate_action_plan(climate_anomaly, soil_result, recommendations)
    ml_prediction = predict_ml_crop(climate, soil_result)

    # Record observation only when explicitly requested
    if farm and request.args.get("record") == "true":
        try:
            record = models.RiskHistory(
                farm_id=farm.id,
                temperature=weather_payload["current"]["temperature"],
                humidity=weather_payload["current"]["humidity"],
                rainfall=weather_payload["seven_day_rainfall"],
                temperature_anomaly=climate_anomaly["temperature_anomaly"],
                rainfall_anomaly=climate_anomaly["rainfall_anomaly_percent"],
                climate_anomaly_score=climate_anomaly["score"],
                heat_stress=climate_anomaly["stress_indicators"]["heat_stress"]["score"],
                excess_rainfall_stress=climate_anomaly["stress_indicators"]["excess_rainfall"]["score"],
                rainfall_deficit_stress=climate_anomaly["stress_indicators"]["drought"]["score"],
                soil_stress=soil_result["soil_stress"],
                crop_name=best_crop["crop"],
                crop_suitability=best_crop["score"],
                crop_failure_risk=risk["crop_failure_risk"],
                crop_resilience=risk["crop_resilience"],
                dominant_risk=climate_anomaly["dominant_risk"]["type"],
                risk_level=risk["risk_level"],
                climate_risk=risk["climate_risk"],
                crop_vulnerability=risk["crop_vulnerability"],
                climate_stress=risk["climate_stress"]
            )
            session.add(record)
            session.commit()
        except Exception as rec_err:
            session.rollback()
            print(f"Risk history logging notice: {rec_err}")

    farm_data = farm.to_dict() if farm else None
    session.close()

    return jsonify({
        "success": True,
        "dashboard": {
            "farm": farm_data,
            "location": location,
            "weather": weather_payload,
            "climate_anomaly": climate_anomaly,
            "soil": soil_result,
            "best_crop": best_crop,
            "ml_prediction": ml_prediction,
            "risk": risk,
            "sowing_window": sowing_window,
            "action_plan": action_plan,
            "top_recommendations": recommendations[:10]
        }
    })


@app.route("/api/crop-recommendation", methods=["GET", "POST"])
def crop_recommendation():
    data = request.get_json(silent=True) or {}
    location = data.get("location", "Maharashtra")
    season = data.get("season", "Kharif")
    soil_input = data.get("soil", {})

    if not isinstance(location, str) or not location.strip():
        return jsonify({
            "success": False,
            "error": "A valid location is required."
        }), 400

    if season not in ("Kharif", "Rabi", "Zaid"):
        return jsonify({
            "success": False,
            "error": "Season must be Kharif, Rabi, or Zaid."
        }), 400

    if request.method == "POST":
        if not isinstance(soil_input, dict):
            return jsonify({
                "success": False,
                "error": "Soil input must be a JSON object."
            }), 400

        if "irrigation_available" not in soil_input:
            return jsonify({
                "success": False,
                "error": "Please specify whether irrigation is available."
            }), 400

        cleaned_soil, errors = validate_api_soil(soil_input)

        if errors:
            return soil_validation_error(errors)
    else:
        cleaned_soil, _ = validate_soil_inputs(soil_input)

    irrigation_available = cleaned_soil.get(
        "irrigation_available", False
    )

    weather_payload = get_weather(location=location)
    climate_anomaly = analyze_climate_variability(
        weather_payload, location
    )
    soil_result = analyze_soil(cleaned_soil)

    climate = {
        "temperature": weather_payload["current"]["temperature"],
        "normal_temperature": climate_anomaly["reference_normals"]["normal_temperature"],
        "rainfall": weather_payload["seven_day_rainfall"],
        "humidity": weather_payload["current"]["humidity"]
    }

    recommendations = []

    for crop_name, crop_profile in CROP_DATABASE.items():
        base_res = calculate_crop_suitability(
            crop_name, climate, soil_result, season
        )

        adj_res = adjust_crop_for_climate_stress(
            crop_name, base_res, climate_anomaly
        )

        crop_risk_calc = calculate_crop_failure_risk(
            climate_anomaly,
            soil_result,
            adj_res,
            weather_payload.get("forecast")
        )

        season_compatible = season in crop_profile["season"]

        irrigation_required = crop_profile.get(
            "irrigation_required", False
        )

        irrigation_compatible = (
            not irrigation_required or irrigation_available
        )

        compatible = season_compatible and irrigation_compatible

        reasons = list(adj_res.get("reasons", []))

        if not season_compatible:
            reasons.append(
                f"This crop is not listed for the selected {season} season."
            )

        if irrigation_required and not irrigation_available:
            reasons.append(
                "This crop requires assured irrigation, which is not available."
            )

        recommendations.append({
            **adj_res,
            "season_compatible": season_compatible,
            "irrigation_compatible": irrigation_compatible,
            "irrigation_required": irrigation_required,
            "compatible": compatible,
            "supported_seasons": crop_profile["season"],
            "reasons": reasons,
            "failure_risk": crop_risk_calc["crop_failure_risk"],
            "risk_level": crop_risk_calc["risk_level"],
            "resilience": crop_risk_calc["resilience_level"],
            "resilience_score": crop_risk_calc["crop_resilience"],
            "explanation": (
                f"Suitability score: {adj_res['score']}/100. "
                f"Season compatibility: "
                f"{'yes' if season_compatible else 'no'}. "
                f"Irrigation compatibility: "
                f"{'yes' if irrigation_compatible else 'no'}."
            )
        })

    recommendations.sort(
        key=lambda item: (
            item["compatible"],
            item["score"]
        ),
        reverse=True
    )

    compatible_recommendations = [
        item for item in recommendations if item["compatible"]
    ]

    ml_prediction = predict_ml_crop(climate, soil_result)

    top_recommendation = (
        compatible_recommendations[0]
        if compatible_recommendations
        else None
    )

    return jsonify({
        "success": True,
        "season": season,
        "location": location,
        "irrigation_available": irrigation_available,
        "top_recommendation": top_recommendation,
        "recommendations": recommendations,
        "compatible_crop_count": len(compatible_recommendations),
        "ml_prediction": ml_prediction,
        "note": (
            "Recommendations prioritize season and irrigation "
            "compatibility, then suitability. Scores and risk values "
            "are decision-support estimates."
        )
    })


@app.route("/api/risk", methods=["POST"])
@app.route("/api/risk-analysis", methods=["POST"])
def risk_endpoint():
    data = request.get_json(silent=True) or {}
    location = data.get("location", "Maharashtra")
    season = data.get("season", "Kharif")
    soil_input = data.get("soil", {})
    crop_name = data.get("crop", "Bajra")

    if not isinstance(location, str) or not location.strip():
        return jsonify({"success": False, "error": "A valid location is required."}), 400
    if season not in ("Kharif", "Rabi", "Zaid"):
        return jsonify({"success": False, "error": "Season must be Kharif, Rabi, or Zaid."}), 400
    if not isinstance(crop_name, str) or crop_name not in CROP_DATABASE:
        return jsonify({"success": False, "error": "Select a supported crop."}), 400

    cleaned_soil, errors = validate_api_soil(soil_input)
    if errors:
        return soil_validation_error(errors)

    weather_payload = get_weather(location=location)
    climate_anomaly = analyze_climate_variability(weather_payload, location)
    soil_result = analyze_soil(cleaned_soil)

    climate = {
        "temperature": weather_payload["current"]["temperature"],
        "rainfall": weather_payload["seven_day_rainfall"],
        "humidity": weather_payload["current"]["humidity"]
    }

    base_res = calculate_crop_suitability(crop_name, climate, soil_result, season)
    adjusted_crop = adjust_crop_for_climate_stress(crop_name, base_res, climate_anomaly)
    risk = calculate_crop_failure_risk(
        climate_anomaly,
        soil_result,
        adjusted_crop,
        weather_payload.get("forecast")
    )

    crop_comparisons = []
    for comparison_crop in CROP_DATABASE:
        base = calculate_crop_suitability(comparison_crop, climate, soil_result, season)
        adjusted = adjust_crop_for_climate_stress(comparison_crop, base, climate_anomaly)
        comparison_risk = calculate_crop_failure_risk(
            climate_anomaly,
            soil_result,
            adjusted,
            weather_payload.get("forecast")
        )
        crop_comparisons.append({
            "crop": comparison_crop,
            "season_compatible": season in CROP_DATABASE[comparison_crop]["season"],
            "suitability": adjusted["score"],
            "failure_risk": comparison_risk["crop_failure_risk"],
            "risk_level": comparison_risk["risk_level"],
            "resilience": comparison_risk["resilience_level"]
        })

    crop_comparisons.sort(key=lambda item: (not item["season_compatible"], item["failure_risk"]))

    return jsonify({
        "success": True,
        "location": location,
        "season": season,
        "crop": crop_name,
        "season_compatible": season in CROP_DATABASE[crop_name]["season"],
        "supported_seasons": CROP_DATABASE[crop_name]["season"],
        "crop_suitability": adjusted_crop,
        "risk": risk,
        "crop_comparisons": crop_comparisons,
        "dominant_risk": climate_anomaly["dominant_risk"],
        "weather": weather_payload,
        "soil": soil_result
    })


@app.route("/api/what-if", methods=["POST"])
def what_if():
    """
    What-If Climate Simulator:
    Rainfall: -90% to +200%
    Temperature: -10°C to +10°C
    Computes modified climate, daily forecast perturbation, crop suitability, and failure risks.
    """
    data = request.get_json(silent=True) or {}
    location = data.get("location", "Maharashtra")
    season = data.get("season", "Kharif")
    soil_input = data.get("soil", {})

    rainfall_val = data.get("rainfall_change_percent") if data.get("rainfall_change_percent") is not None else data.get("rainfall_change")
    rainfall_change = safe_float(rainfall_val, 0.0)
    temperature_change = safe_float(data.get("temperature_change"), 0.0)

    # Validate bounds
    rainfall_change = max(-90.0, min(200.0, rainfall_change))
    temperature_change = max(-10.0, min(10.0, temperature_change))

        # Base weather: reuse the frontend's live baseline when valid.
    submitted_weather = data.get("baseline_weather") or {}

    try:
        submitted_current = submitted_weather.get("current", {})
        submitted_forecast = submitted_weather.get("forecast")

        if (
            isinstance(submitted_current, dict)
            and isinstance(submitted_forecast, list)
            and submitted_current.get("temperature") is not None
            and submitted_current.get("humidity") is not None
            and submitted_weather.get("seven_day_rainfall") is not None
        ):
            weather = submitted_weather
        else:
            weather = get_weather(location=location)

        base_temp = float(weather["current"]["temperature"])
        base_7d_rain = float(weather["seven_day_rainfall"])
        base_humidity = float(weather["current"]["humidity"])

    except (TypeError, ValueError, KeyError, AttributeError):
        weather = get_weather(location=location)
        base_temp = float(weather["current"]["temperature"])
        base_7d_rain = float(weather["seven_day_rainfall"])
        base_humidity = float(weather["current"]["humidity"])

    # Perturbed weather
    modified_temp = round(base_temp + temperature_change, 1)

    # Apply percentage change, then add absolute rainfall in mm.
    rainfall_addition_mm = safe_float(
        data.get("rainfall_addition_mm"),
        0.0
    )
    rainfall_addition_mm = max(
        0.0,
        min(100.0, rainfall_addition_mm)
    )

    percentage_adjusted_rainfall = max(
        0.0,
        base_7d_rain * (1.0 + (rainfall_change / 100.0))
    )

    modified_7d_rain = round(
        percentage_adjusted_rainfall + rainfall_addition_mm,
        1
    )

    # Perturb the 7-day forecast.
    original_forecast = weather.get("forecast", [])
    modified_forecast = []

    base_daily_rainfall = [
        max(
            0.0,
            float(day.get("precipitation_sum", 0.0))
        )
        for day in original_forecast
    ]

    percentage_adjusted_daily = [
        rainfall * (1.0 + (rainfall_change / 100.0))
        for rainfall in base_daily_rainfall
    ]

    forecast_count = len(original_forecast)

    if forecast_count > 0:
        adjusted_total = sum(percentage_adjusted_daily)
        rainfall_difference = max(
            0.0,
            percentage_adjusted_rainfall - adjusted_total
        )

        # Reconcile any difference between the reported 7-day
        # total and the sum of the daily forecast.
        if adjusted_total > 0:
            daily_weights = [
                rainfall / adjusted_total
                for rainfall in percentage_adjusted_daily
            ]
        else:
            daily_weights = [
                1.0 / forecast_count
                for _ in original_forecast
            ]

        for index, day in enumerate(original_forecast):
            d_p_mod = (
                percentage_adjusted_daily[index]
                + rainfall_difference * daily_weights[index]
                + rainfall_addition_mm / forecast_count
            )

            modified_forecast.append({
                **day,
                "temp_max": round(
                    float(day.get("temp_max", 30.0))
                    + temperature_change,
                    1
                ),
                "temp_min": round(
                    float(day.get("temp_min", 20.0))
                    + temperature_change,
                    1
                ),
                "precipitation_sum": round(d_p_mod, 1)
            })

        # Keep the displayed seven-day total consistent with
        # the rounded daily forecast values.
        modified_7d_rain = round(
            sum(day["precipitation_sum"] for day in modified_forecast),
            1
        )

    modified_weather = {
        **weather,
        "current": {
            **weather["current"],
            "temperature": modified_temp
        },
        "forecast": modified_forecast,
        "seven_day_rainfall": modified_7d_rain
    }

    climate_anomaly = analyze_climate_variability(modified_weather, location)
    soil_result = analyze_soil(soil_input)
    # Calculate original baseline climate independently.
    baseline_anomaly = analyze_climate_variability(weather, location)

    baseline_climate = {
        "temperature": base_temp,
        "normal_temperature": baseline_anomaly["reference_normals"]["normal_temperature"],
        "rainfall": base_7d_rain,
        "humidity": base_humidity
    }
    # Calculate baseline crop recommendations.
    baseline_recommendations = []
    for crop_name in CROP_DATABASE:
        base_res = calculate_crop_suitability(
            crop_name,
            baseline_climate,
            soil_result,
            season
        )
        adj_res = adjust_crop_for_climate_stress(
            crop_name,
            base_res,
            baseline_anomaly
        )
        c_risk = calculate_crop_failure_risk(
            baseline_anomaly,
            soil_result,
            adj_res,
            weather.get("forecast", [])
        )
        baseline_recommendations.append({
            **adj_res,
            "failure_risk": c_risk["crop_failure_risk"],
            "risk_level": c_risk["risk_level"],
            "resilience": c_risk["resilience_level"]
        })
    baseline_recommendations.sort(
        key=lambda x: x["score"],
        reverse=True
    )
    baseline_best_crop = baseline_recommendations[0]
    baseline_selected_risk = calculate_crop_failure_risk(
        baseline_anomaly,
        soil_result,
        baseline_best_crop,
        weather.get("forecast", [])
    )
    # Modified scenario climate.
    climate = {
        "temperature": modified_temp,
        "normal_temperature": climate_anomaly["reference_normals"]["normal_temperature"],
        "rainfall": modified_7d_rain,
        "humidity": base_humidity
    }

    recommendations = []
    for crop_name in CROP_DATABASE:
        base_res = calculate_crop_suitability(crop_name, climate, soil_result, season)
        adj_res = adjust_crop_for_climate_stress(crop_name, base_res, climate_anomaly)
        c_risk = calculate_crop_failure_risk(climate_anomaly, soil_result, adj_res, modified_forecast)

        recommendations.append({
            **adj_res,
            "failure_risk": c_risk["crop_failure_risk"],
            "risk_level": c_risk["risk_level"],
            "resilience": c_risk["resilience_level"]
        })

    recommendations.sort(key=lambda x: x["score"], reverse=True)
    best_crop = recommendations[0]

    # Explicit calculation for selected crop (Fixing Bug 1)
    selected_crop_risk = calculate_crop_failure_risk(
        climate_anomaly,
        soil_result,
        best_crop,
        modified_forecast
    )

    # Ensure selected simulated top crop's failure risk matches its crop comparison value
    best_crop["failure_risk"] = selected_crop_risk["crop_failure_risk"]
    best_crop["risk_level"] = selected_crop_risk["risk_level"]

    # Scenario-specific actions
    scenario_actions = generate_action_plan(climate_anomaly, soil_result, recommendations)

    # ML model prediction for perturbed scenario
    ml_prediction = predict_ml_crop(climate, soil_result)

    return jsonify({
        "success": True,
                "baseline": {
    "crop": baseline_best_crop,
    "suitability": baseline_best_crop.get("score", 0),
    "risk": baseline_selected_risk.get(
        "crop_failure_risk",
        baseline_selected_risk.get("score", 0)
    ),
    "risk_level": baseline_selected_risk.get(
        "risk_level",
        "Unknown"
    ),
    "resilience": baseline_selected_risk.get(
        "crop_resilience",
        baseline_selected_risk.get("resilience", 0)
    )
},
        "scenario": {
            "rainfall_change_percent": rainfall_change,
            "rainfall_addition_mm": rainfall_addition_mm,
            "temperature_change": temperature_change,
            "baseline_temperature": base_temp,
            "baseline_rainfall": base_7d_rain,
            "modified_temperature": modified_temp,
            "modified_rainfall": modified_7d_rain
        },
        "climate_anomaly": climate_anomaly,
        "selected_crop_failure_risk": selected_crop_risk,
        "best_crop": best_crop,
        "recommendations": recommendations,
        "ml_prediction": ml_prediction,
        "forecast_series": selected_crop_risk["forecast_series"],
        "forecast_lowest": selected_crop_risk["forecast_lowest"],
        "forecast_peak": selected_crop_risk["forecast_peak"],
        "forecast_average": selected_crop_risk["forecast_average"],
        "dominant_risk": climate_anomaly["dominant_risk"],
        "actions": scenario_actions
    })


# ==========================================================
# FARM PROFILE & HISTORICAL RISK API
# ==========================================================

@app.route("/api/farms", methods=["GET", "POST"])
def farms_endpoint():
    session = get_session()
    try:
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            name = data.get("name", "My Farm").strip()
            location = data.get("location", "Maharashtra").strip()
            lat = safe_float(data.get("latitude"), 19.7515)
            lon = safe_float(data.get("longitude"), 75.7139)

            farm = models.Farm(
                name=name,
                farmer_name=data.get("farmer_name", "Farmer"),
                location=location,
                latitude=lat,
                longitude=lon,
                state=data.get("state", location),
                district=data.get("district", ""),
                farm_area=safe_float(data.get("farm_area"), 5.0),
                soil_type=data.get("soil_type", "Loamy"),
                ph=safe_float(data.get("ph"), 6.7),
                nitrogen=safe_float(data.get("nitrogen"), 60.0),
                phosphorus=safe_float(data.get("phosphorus"), 45.0),
                potassium=safe_float(data.get("potassium"), 50.0),
                soil_moisture=safe_float(data.get("soil_moisture"), 55.0),
                irrigation_available=bool(data.get("irrigation_available", True)),
                current_crop=data.get("current_crop", "Bajra"),
                current_crop_stage=data.get("current_crop_stage", "Vegetative"),
                season=data.get("season", "Kharif"),
                sowing_date=data.get("sowing_date", datetime.now().strftime("%Y-%m-%d")),
                expected_harvest_date=data.get("expected_harvest_date")
            )
            session.add(farm)
            session.commit()
            result = farm.to_dict()
            return jsonify({"success": True, "message": "Farm profile created successfully", "farm": result}), 201

        # GET all farms
        farms = session.query(models.Farm).order_by(models.Farm.id.desc()).all()
        return jsonify({"success": True, "count": len(farms), "farms": [f.to_dict() for f in farms]})

    except Exception as err:
        session.rollback()
        return jsonify({"success": False, "error": str(err)}), 500
    finally:
        session.close()


@app.route("/api/farms/<int:farm_id>", methods=["GET", "PUT", "DELETE"])
def single_farm_endpoint(farm_id):
    session = get_session()
    try:
        farm = session.query(models.Farm).filter_by(id=farm_id).first()
        if not farm:
            return jsonify({"success": False, "error": "Farm not found"}), 404

        if request.method == "GET":
            return jsonify({"success": True, "farm": farm.to_dict()})

        if request.method == "DELETE":
            session.delete(farm)
            session.commit()
            return jsonify({"success": True, "message": "Farm profile deleted successfully"})

        # PUT update
        data = request.get_json(silent=True) or {}
        for key in [
            "name", "farmer_name", "location", "latitude", "longitude",
            "state", "district", "farm_area", "soil_type", "ph", "nitrogen",
            "phosphorus", "potassium", "soil_moisture", "irrigation_available",
            "current_crop", "current_crop_stage", "season", "sowing_date",
            "expected_harvest_date"
        ]:
            if key in data:
                setattr(farm, key, data[key])

        session.commit()
        return jsonify({"success": True, "message": "Farm profile updated successfully", "farm": farm.to_dict()})

    except Exception as err:
        session.rollback()
        return jsonify({"success": False, "error": str(err)}), 500
    finally:
        session.close()


@app.route("/api/risk-history", methods=["GET", "POST"])
def risk_history_endpoint():
    session = get_session()
    try:
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            record = models.RiskHistory(
                farm_id=data.get("farm_id"),
                temperature=safe_float(data.get("temperature"), 28.0),
                humidity=safe_float(data.get("humidity"), 60.0),
                rainfall=safe_float(data.get("rainfall"), 0.0),
                temperature_anomaly=safe_float(data.get("temperature_anomaly"), 0.0),
                rainfall_anomaly=safe_float(data.get("rainfall_anomaly"), 0.0),
                climate_anomaly_score=safe_float(data.get("climate_anomaly_score"), 25.0),
                heat_stress=safe_float(data.get("heat_stress"), 10.0),
                excess_rainfall_stress=safe_float(data.get("excess_rainfall_stress"), 10.0),
                rainfall_deficit_stress=safe_float(data.get("rainfall_deficit_stress"), 10.0),
                soil_stress=safe_float(data.get("soil_stress"), 20.0),
                crop_name=data.get("crop_name", "Bajra"),
                crop_suitability=safe_float(data.get("crop_suitability"), 80.0),
                crop_failure_risk=safe_float(data.get("crop_failure_risk"), 30.0),
                crop_resilience=safe_float(data.get("crop_resilience"), 70.0),
                dominant_risk=data.get("dominant_risk", "Normal Conditions"),
                risk_level=data.get("risk_level", "Moderate"),
                climate_risk=safe_float(data.get("climate_risk"), 25.0),
                crop_vulnerability=safe_float(data.get("crop_vulnerability"), 30.0),
                climate_stress=safe_float(data.get("climate_stress"), 20.0)
            )
            session.add(record)
            session.commit()
            return jsonify({"success": True, "record": record.to_dict()}), 201

        # GET history
        farm_id = request.args.get("farm_id")
        limit = min(int(request.args.get("limit", 30)), 100)

        query = session.query(models.RiskHistory)
        if farm_id:
            query = query.filter_by(farm_id=int(farm_id))

        records = query.order_by(models.RiskHistory.id.desc()).limit(limit).all()
        # Return in chronological order
        records.reverse()

        return jsonify({
            "success": True,
            "count": len(records),
            "records": [r.to_dict() for r in records]
        })

    except Exception as err:
        session.rollback()
        return jsonify({"success": False, "error": str(err)}), 500
    finally:
        session.close()


@app.route("/api/history/summary", methods=["GET"])
def history_summary():
    session = get_session()
    try:
        farm_id = request.args.get("farm_id")
        query = session.query(models.RiskHistory)
        if farm_id:
            query = query.filter_by(farm_id=int(farm_id))

        records = query.order_by(models.RiskHistory.id.asc()).all()

        if not records:
            return jsonify({
                "success": True,
                "has_data": False,
                "message": "No historical risk records yet. Run an analysis on your farm to record initial observations."
            })

        risks = [r.crop_failure_risk for r in records]
        current_risk = risks[-1]
        prev_risk = risks[-2] if len(risks) >= 2 else current_risk

        risk_change = round(current_risk - prev_risk, 1)
        pct_change = round((risk_change / prev_risk * 100.0), 1) if prev_risk > 0 else 0.0

        if risk_change > 3.0:
            trend_direction = "Increasing"
        elif risk_change < -3.0:
            trend_direction = "Decreasing"
        else:
            trend_direction = "Stable"

        # Dominant risk frequency
        dominant_counts = {}
        for r in records:
            d_type = r.dominant_risk
            dominant_counts[d_type] = dominant_counts.get(d_type, 0) + 1
        top_historical_risk = max(dominant_counts.items(), key=lambda x: x[1])[0] if dominant_counts else "None"

        # 7-day and 30-day time series points
        history_points = []
        for r in records[-30:]:
            history_points.append({
                "date": r.timestamp.strftime("%d %b") if r.timestamp else "N/A",
                "risk": r.crop_failure_risk,
                "anomaly": r.climate_anomaly_score,
                "resilience": r.crop_resilience,
                "crop": r.crop_name
            })

        return jsonify({
            "success": True,
            "has_data": True,
            "total_records": len(records),
            "current_risk": round(current_risk, 1),
            "previous_risk": round(prev_risk, 1),
            "risk_change": risk_change,
            "percentage_change": pct_change,
            "trend_direction": trend_direction,
            "average_risk": round(sum(risks) / len(risks), 1),
            "minimum_risk": round(min(risks), 1),
            "maximum_risk": round(max(risks), 1),
            "dominant_historical_risk": top_historical_risk,
            "history_points": history_points
        })

    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500
    finally:
        session.close()


@app.route("/api/assistant", methods=["POST"])
@app.route("/api/ai-chat", methods=["POST"])
def ai_assistant():
    try:
        data = request.get_json(silent=True) or {}
        question = str(data.get("question", "")).strip()

        if not question:
            return jsonify({"success": False, "error": "Please enter a question."}), 400

        if gemini_client is None:
            return jsonify({"success": False, "error": "Gemini API is not configured."}), 503

        climate = data.get("climate", {})
        soil = data.get("soil", {})
        crop = data.get("crop", {})
        risk = data.get("risk", {})
        location = data.get("location", "Maharashtra")
        weather = data.get("weather", {})
        scenario = data.get("scenario", {})

        prompt = f"""
You are ClimateTwin AI Farmer Assistant, an intelligent agricultural decision-support advisor.

Current Farm Context:
- Location / Zone: {location}
- Live Weather: {weather}
- Climate Anomaly & Stress: {climate}
- Soil Condition: {soil}
- Current Crop Recommendation: {crop}
- Failure Risk Index: {risk}
- Active What-If Scenario: {scenario if scenario else 'None (Baseline)'}

Farmer Question:
{question}

Instructions:
- Answer in clear, practical, farmer-friendly language.
- Explain the underlying agronomic reasons (e.g. why Bajra or Jowar was recommended under drought or heat stress).
- Never claim certainty when data is limited.
- Do not override deterministic risk or suitability outputs.
- Never prescribe dangerous or unverified pesticide dosages.
- Keep the response directly applicable to Indian farming realities.
"""

        answer, used_model = generate_gemini_response(prompt)

        return jsonify({
            "success": True,
            "answer": answer,
            "model": used_model
        })

    except Exception as error:
        return jsonify({"success": False, "error": str(error)}), 500


@app.route("/api/plant-analysis", methods=["POST"])
@app.route("/api/scan-plant", methods=["POST"])
def plant_analysis():
    try:
        if gemini_client is None:
            return jsonify({"success": False, "error": "Gemini API is not configured."}), 503

        files = request.files.getlist("images")
        if not files:
            return jsonify({"success": False, "error": "Please upload at least one plant photo."}), 400

        if len(files) > 5:
            return jsonify({"success": False, "error": "Maximum 5 images allowed."}), 400

        location = request.form.get("location", "Unknown")
        climate_str = request.form.get("climate", "{}")
        crop_name = request.form.get("crop", "Unknown")

        prompt = f"""
You are ClimateTwin AI Plant Doctor.
Farm Context: Location: {location}, Crop: {crop_name}, Climate: {climate_str}.

Analyze the uploaded plant image or images carefully.
Clearly distinguish visible visual symptoms from general climate-based risk.

Provide a structured assessment using EXACTLY these headers:
Plant:
Condition:
Confidence:
Main concern:
Recommended first action:
Visible symptoms:
Possible causes:
Recommended next steps:
Image quality:

Important guidelines:
- Do not invent diseases without visible evidence.
- If species or pathogen cannot be identified with certainty, say Unknown or Uncertain.
- Differentiate fungal/bacterial disease from nutrient deficiency, pest damage, or heat/moisture scorch.
- Avoid dangerous pesticide dosage advice.
"""

        contents = [prompt]
        valid_images = 0

        for file in files:
            if not file.mimetype or not file.mimetype.startswith("image/"):
                continue
            image_bytes = file.read()
            if not image_bytes:
                continue
            contents.append(
                types.Part.from_bytes(data=image_bytes, mime_type=file.mimetype)
            )
            valid_images += 1

        if valid_images == 0:
            return jsonify({"success": False, "error": "No valid image files uploaded."}), 400

        result, used_model = generate_gemini_response(contents)

        return jsonify({
            "success": True,
            "result": result,
            "imageCount": valid_images,
            "model": used_model
        })

    except Exception as error:
        return jsonify({"success": False, "error": str(error)}), 500



@app.route("/api/model-info", methods=["GET"])
def model_info():
    if crop_model is None:
        return jsonify({
            "success": False,
            "model": "Random Forest",
            "status": "error",
            "error": model_error
        }), 500

    metadata = model_metadata or {}

    validation_accuracy = metadata.get("holdout_accuracy")
    evaluation_status = metadata.get("evaluation_status", "not_recorded")

    return jsonify({
        "success": True,
        "model": "Random Forest (300 estimators)",
        "status": "loaded",
        "features": FEATURES,
        "classes": [str(c) for c in crop_model.classes_],
        "number_of_classes": len(crop_model.classes_),
        "validation_accuracy": (
            round(validation_accuracy * 100, 4)
            if isinstance(validation_accuracy, (int, float))
            else None
        ),
        "validation_status": evaluation_status,
        "evaluation_method": metadata.get("evaluation_method", "Stratified 80/20 holdout split"),
        "test_samples": metadata.get("testing_samples"),
        "dataset_rows": metadata.get("dataset_rows"),
        "dataset": metadata.get("dataset"),
        "trained_at_utc": metadata.get("trained_at_utc")
    })



@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"success": False, "error": "Internal server error"}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
