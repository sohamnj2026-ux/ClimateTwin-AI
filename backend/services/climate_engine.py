import math
from datetime import datetime

# Regional Reference Normals (Monthly Mean Temp in °C, Monthly Rainfall in mm, Relative Humidity in %)
# Serving as standardized regional climatological reference baselines across all modules
REGIONAL_REFERENCE_NORMALS = {
    "maharashtra": {
        1: {"temp": 22.0, "rain": 4.0, "humidity": 45},
        2: {"temp": 24.5, "rain": 3.0, "humidity": 40},
        3: {"temp": 28.5, "rain": 6.0, "humidity": 38},
        4: {"temp": 31.5, "rain": 12.0, "humidity": 42},
        5: {"temp": 32.0, "rain": 28.0, "humidity": 55},
        6: {"temp": 28.5, "rain": 190.0, "humidity": 78},
        7: {"temp": 26.0, "rain": 260.0, "humidity": 85},
        8: {"temp": 25.5, "rain": 210.0, "humidity": 86},
        9: {"temp": 26.5, "rain": 160.0, "humidity": 80},
        10: {"temp": 26.0, "rain": 65.0, "humidity": 65},
        11: {"temp": 23.5, "rain": 18.0, "humidity": 55},
        12: {"temp": 21.5, "rain": 5.0, "humidity": 48}
    },
    "madhya pradesh": {
        1: {"temp": 18.5, "rain": 12.0, "humidity": 52},
        2: {"temp": 21.5, "rain": 10.0, "humidity": 42},
        3: {"temp": 27.0, "rain": 8.0, "humidity": 32},
        4: {"temp": 32.5, "rain": 5.0, "humidity": 28},
        5: {"temp": 35.0, "rain": 15.0, "humidity": 35},
        6: {"temp": 31.5, "rain": 140.0, "humidity": 65},
        7: {"temp": 26.5, "rain": 320.0, "humidity": 86},
        8: {"temp": 25.5, "rain": 300.0, "humidity": 88},
        9: {"temp": 26.0, "rain": 170.0, "humidity": 82},
        10: {"temp": 25.0, "rain": 30.0, "humidity": 60},
        11: {"temp": 21.5, "rain": 12.0, "humidity": 55},
        12: {"temp": 18.0, "rain": 8.0, "humidity": 54}
    },
    "gujarat": {
        1: {"temp": 20.5, "rain": 1.0, "humidity": 48},
        2: {"temp": 23.0, "rain": 1.0, "humidity": 42},
        3: {"temp": 28.0, "rain": 2.0, "humidity": 40},
        4: {"temp": 32.0, "rain": 3.0, "humidity": 45},
        5: {"temp": 33.5, "rain": 10.0, "humidity": 60},
        6: {"temp": 32.0, "rain": 110.0, "humidity": 70},
        7: {"temp": 28.5, "rain": 310.0, "humidity": 82},
        8: {"temp": 27.5, "rain": 230.0, "humidity": 84},
        9: {"temp": 28.5, "rain": 130.0, "humidity": 78},
        10: {"temp": 28.5, "rain": 20.0, "humidity": 55},
        11: {"temp": 25.0, "rain": 5.0, "humidity": 50},
        12: {"temp": 21.5, "rain": 1.0, "humidity": 50}
    },
    "karnataka": {
        1: {"temp": 22.5, "rain": 2.0, "humidity": 55},
        2: {"temp": 25.0, "rain": 4.0, "humidity": 48},
        3: {"temp": 28.0, "rain": 12.0, "humidity": 46},
        4: {"temp": 29.5, "rain": 45.0, "humidity": 58},
        5: {"temp": 28.5, "rain": 90.0, "humidity": 68},
        6: {"temp": 25.0, "rain": 210.0, "humidity": 82},
        7: {"temp": 24.0, "rain": 290.0, "humidity": 86},
        8: {"temp": 24.0, "rain": 220.0, "humidity": 86},
        9: {"temp": 24.8, "rain": 160.0, "humidity": 82},
        10: {"temp": 25.0, "rain": 150.0, "humidity": 78},
        11: {"temp": 23.5, "rain": 55.0, "humidity": 68},
        12: {"temp": 22.0, "rain": 12.0, "humidity": 60}
    },
    "rajasthan": {
        1: {"temp": 15.5, "rain": 5.0, "humidity": 50},
        2: {"temp": 19.0, "rain": 6.0, "humidity": 42},
        3: {"temp": 25.5, "rain": 4.0, "humidity": 30},
        4: {"temp": 31.5, "rain": 5.0, "humidity": 25},
        5: {"temp": 35.5, "rain": 18.0, "humidity": 32},
        6: {"temp": 34.5, "rain": 65.0, "humidity": 50},
        7: {"temp": 30.5, "rain": 190.0, "humidity": 72},
        8: {"temp": 29.0, "rain": 180.0, "humidity": 78},
        9: {"temp": 29.5, "rain": 85.0, "humidity": 68},
        10: {"temp": 27.0, "rain": 10.0, "humidity": 45},
        11: {"temp": 21.0, "rain": 4.0, "humidity": 45},
        12: {"temp": 16.5, "rain": 3.0, "humidity": 52}
    },
    "punjab": {
        1: {"temp": 12.0, "rain": 22.0, "humidity": 75},
        2: {"temp": 15.5, "rain": 25.0, "humidity": 68},
        3: {"temp": 21.0, "rain": 22.0, "humidity": 56},
        4: {"temp": 27.5, "rain": 14.0, "humidity": 40},
        5: {"temp": 32.5, "rain": 18.0, "humidity": 38},
        6: {"temp": 34.0, "rain": 65.0, "humidity": 52},
        7: {"temp": 31.0, "rain": 190.0, "humidity": 76},
        8: {"temp": 30.0, "rain": 170.0, "humidity": 80},
        9: {"temp": 28.5, "rain": 95.0, "humidity": 72},
        10: {"temp": 24.5, "rain": 15.0, "humidity": 60},
        11: {"temp": 18.5, "rain": 6.0, "humidity": 62},
        12: {"temp": 13.5, "rain": 10.0, "humidity": 72}
    },
    "haryana": {
        1: {"temp": 13.5, "rain": 15.0, "humidity": 72},
        2: {"temp": 17.0, "rain": 18.0, "humidity": 65},
        3: {"temp": 22.5, "rain": 15.0, "humidity": 52},
        4: {"temp": 29.0, "rain": 10.0, "humidity": 36},
        5: {"temp": 33.5, "rain": 20.0, "humidity": 38},
        6: {"temp": 34.0, "rain": 65.0, "humidity": 54},
        7: {"temp": 30.5, "rain": 180.0, "humidity": 78},
        8: {"temp": 29.5, "rain": 160.0, "humidity": 82},
        9: {"temp": 28.5, "rain": 90.0, "humidity": 74},
        10: {"temp": 25.0, "rain": 12.0, "humidity": 58},
        11: {"temp": 19.5, "rain": 5.0, "humidity": 58},
        12: {"temp": 14.5, "rain": 8.0, "humidity": 68}
    },
    "uttar pradesh": {
        1: {"temp": 15.0, "rain": 14.0, "humidity": 72},
        2: {"temp": 18.5, "rain": 15.0, "humidity": 62},
        3: {"temp": 24.5, "rain": 10.0, "humidity": 45},
        4: {"temp": 30.5, "rain": 8.0, "humidity": 35},
        5: {"temp": 33.5, "rain": 22.0, "humidity": 42},
        6: {"temp": 33.0, "rain": 110.0, "humidity": 62},
        7: {"temp": 29.5, "rain": 290.0, "humidity": 82},
        8: {"temp": 29.0, "rain": 270.0, "humidity": 84},
        9: {"temp": 28.0, "rain": 180.0, "humidity": 80},
        10: {"temp": 25.5, "rain": 35.0, "humidity": 65},
        11: {"temp": 20.5, "rain": 6.0, "humidity": 62},
        12: {"temp": 16.0, "rain": 8.0, "humidity": 70}
    },
    "andhra pradesh": {
        1: {"temp": 24.0, "rain": 6.0, "humidity": 65},
        2: {"temp": 26.5, "rain": 8.0, "humidity": 62},
        3: {"temp": 29.5, "rain": 12.0, "humidity": 60},
        4: {"temp": 32.0, "rain": 22.0, "humidity": 62},
        5: {"temp": 33.5, "rain": 55.0, "humidity": 65},
        6: {"temp": 31.0, "rain": 115.0, "humidity": 70},
        7: {"temp": 28.5, "rain": 160.0, "humidity": 78},
        8: {"temp": 28.0, "rain": 150.0, "humidity": 80},
        9: {"temp": 28.0, "rain": 155.0, "humidity": 80},
        10: {"temp": 27.5, "rain": 170.0, "humidity": 80},
        11: {"temp": 25.5, "rain": 90.0, "humidity": 74},
        12: {"temp": 23.5, "rain": 18.0, "humidity": 70}
    },
    "tamil nadu": {
        1: {"temp": 25.0, "rain": 25.0, "humidity": 75},
        2: {"temp": 26.5, "rain": 14.0, "humidity": 70},
        3: {"temp": 28.5, "rain": 18.0, "humidity": 68},
        4: {"temp": 30.5, "rain": 40.0, "humidity": 70},
        5: {"temp": 31.5, "rain": 65.0, "humidity": 68},
        6: {"temp": 30.5, "rain": 50.0, "humidity": 65},
        7: {"temp": 29.5, "rain": 70.0, "humidity": 68},
        8: {"temp": 29.0, "rain": 95.0, "humidity": 70},
        9: {"temp": 28.5, "rain": 120.0, "humidity": 74},
        10: {"temp": 27.5, "rain": 240.0, "humidity": 82},
        11: {"temp": 26.0, "rain": 260.0, "humidity": 84},
        12: {"temp": 25.0, "rain": 110.0, "humidity": 80}
    }
}

DEFAULT_MONTHLY_REFERENCE = {
    1: {"temp": 18.0, "rain": 15.0, "humidity": 60},
    2: {"temp": 21.0, "rain": 15.0, "humidity": 55},
    3: {"temp": 26.0, "rain": 15.0, "humidity": 45},
    4: {"temp": 30.5, "rain": 20.0, "humidity": 45},
    5: {"temp": 33.0, "rain": 40.0, "humidity": 50},
    6: {"temp": 31.0, "rain": 130.0, "humidity": 70},
    7: {"temp": 28.0, "rain": 260.0, "humidity": 82},
    8: {"temp": 27.5, "rain": 240.0, "humidity": 84},
    9: {"temp": 27.5, "rain": 150.0, "humidity": 78},
    10: {"temp": 26.0, "rain": 50.0, "humidity": 65},
    11: {"temp": 22.0, "rain": 20.0, "humidity": 60},
    12: {"temp": 18.5, "rain": 10.0, "humidity": 60}
}

# EXACT Crop Stress Tolerance Profiles (from Project Specification Section 8)
CROP_STRESS_PROFILES = {
    "Rice": {"heat_tolerance": 65, "rain_tolerance": 95, "drought_tolerance": 25},
    "Wheat": {"heat_tolerance": 35, "rain_tolerance": 40, "drought_tolerance": 65},
    "Maize": {"heat_tolerance": 60, "rain_tolerance": 45, "drought_tolerance": 55},
    "Bajra": {"heat_tolerance": 90, "rain_tolerance": 35, "drought_tolerance": 90},
    "Jowar": {"heat_tolerance": 85, "rain_tolerance": 45, "drought_tolerance": 85},
    "Cotton": {"heat_tolerance": 80, "rain_tolerance": 40, "drought_tolerance": 55},
    "Soybean": {"heat_tolerance": 65, "rain_tolerance": 45, "drought_tolerance": 50},
    "Groundnut": {"heat_tolerance": 70, "rain_tolerance": 50, "drought_tolerance": 60},
    "Chickpea": {"heat_tolerance": 40, "rain_tolerance": 45, "drought_tolerance": 75},
    "Pigeon Pea": {"heat_tolerance": 75, "rain_tolerance": 55, "drought_tolerance": 80}
}


def safe_float(value, default=0.0):
    try:
        number = float(value)
        return number if math.isfinite(number) else default
    except (TypeError, ValueError):
        return default


def clamp(value, minimum=0.0, maximum=100.0):
    return max(minimum, min(maximum, float(value)))



def get_regional_reference_normal(location_name=None, month=None):
    """
    Retrieves a regional reference normal for a location and month.

    City names are mapped to their corresponding state-level reference
    dataset. These values are regional estimates, not city-specific
    meteorological station observations.
    """
    if month is None:
        month = datetime.now().month

    month = max(1, min(12, int(month)))

    location = str(location_name or "maharashtra").strip().lower()

    city_to_state = {
        "pune": "maharashtra",
        "mumbai": "maharashtra",
        "nagpur": "maharashtra",
        "nashik": "maharashtra",
        "aurangabad": "maharashtra",
        "chhatrapati sambhajinagar": "maharashtra",
        "kolhapur": "maharashtra",
        "indore": "madhya pradesh",
        "bhopal": "madhya pradesh",
        "gwalior": "madhya pradesh",
        "jaipur": "rajasthan",
        "jodhpur": "rajasthan",
        "udaipur": "rajasthan",
        "ahmedabad": "gujarat",
        "surat": "gujarat",
        "vadodara": "gujarat",
        "bengaluru": "karnataka",
        "bangalore": "karnataka",
        "mysuru": "karnataka",
        "chandigarh": "punjab",
        "ludhiana": "punjab",
        "amritsar": "punjab",
        "gurugram": "haryana",
        "faridabad": "haryana",
        "lucknow": "uttar pradesh",
        "kanpur": "uttar pradesh",
        "varanasi": "uttar pradesh",
        "vijayawada": "andhra pradesh",
        "visakhapatnam": "andhra pradesh",
        "amaravati": "andhra pradesh",
        "chennai": "tamil nadu",
        "coimbatore": "tamil nadu",
        "madurai": "tamil nadu"
    }

    # Split location strings into individual components.
    location_parts = [
        part.strip()
        for part in location.replace(",", " ").split()
    ]

    matched_state = None

    # First identify an explicitly supplied state.
    for key in REGIONAL_REFERENCE_NORMALS:
        if key in location:
            matched_state = key
            break

    # If no state is supplied, identify a known city.
    if matched_state is None:
        for city, state in city_to_state.items():
            if city in location:
                matched_state = state
                break

    # Select the appropriate regional reference dataset.
    if matched_state:
        normal = REGIONAL_REFERENCE_NORMALS[matched_state][month]
        reference_source = "State-level regional reference estimate"
    else:
        normal = DEFAULT_MONTHLY_REFERENCE[month]
        reference_source = "Generic fallback reference estimate"

    return {
        "month": month,
        "normal_temperature": normal["temp"],
        "normal_monthly_rainfall": normal["rain"],
        "normal_humidity": normal["humidity"],
        "normal_7day_rainfall": round(
            normal["rain"] * (7.0 / 30.0), 1
        ),
        "reference_source": reference_source
    }



def analyze_climate_variability(weather_data, location_name="Maharashtra", override_normals=None):
    """
    Computes real-time climate anomalies, separate excess/deficit rainfall stress,
    heat stress, drought stress, and composite climate anomaly score.
    """
    current = weather_data.get("current", {})
    forecast = weather_data.get("forecast", [])
    seven_day_rain = float(weather_data.get("seven_day_rainfall", 0.0))

    current_temp = float(current.get("temperature", 28.0))
    current_humidity = float(current.get("humidity", 60.0))
    current_precip = float(current.get("precipitation", 0.0))

    # Reference Normals
    normals = override_normals or get_regional_reference_normal(location_name)
    normal_temp = normals["normal_temperature"]
    normal_monthly_rain = normals["normal_monthly_rainfall"]
    normal_7day_rain = max(
    float(normals["normal_7day_rainfall"]),
    0.5
)

    # 1. Temperature Anomaly (°C)
    temp_anomaly = round(current_temp - normal_temp, 2)

    if temp_anomaly >= 3.0:
        temp_status = "Extreme heat anomaly"
    elif temp_anomaly >= 1.5:
        temp_status = "Above normal temperature"
    elif temp_anomaly <= -3.0:
        temp_status = "Extreme cold anomaly"
    elif temp_anomaly <= -1.5:
        temp_status = "Below normal temperature"
    else:
        temp_status = "Near normal temperature"

    # 2. Rainfall Anomaly (%) using 7-day rainfall vs 7-day reference
    rainfall_anomaly_pct = round(((seven_day_rain - normal_7day_rain) / normal_7day_rain) * 100.0, 1)

    if rainfall_anomaly_pct >= 50.0:
        rain_status = "Severe excess rainfall"
    elif rainfall_anomaly_pct >= 25.0:
        rain_status = "Above normal rainfall"
    elif rainfall_anomaly_pct <= -50.0:
        rain_status = "Severe rainfall deficit"
    elif rainfall_anomaly_pct <= -25.0:
        rain_status = "Rainfall deficit"
    else:
        rain_status = "Near normal rainfall"

        # 3. Heat Stress Detection
    max_forecast_temp = max(
        (float(d.get("temp_max", current_temp)) for d in forecast),
        default=current_temp
    )

    heatwave_days = sum(
        1 for d in forecast
        if float(d.get("temp_max", 0.0)) >= 36.0
    )

    # Heat stress is based on absolute temperatures and forecast exposure.
    # Temperature anomaly remains a separate climate indicator.
    if current_temp >= 40.0 or max_forecast_temp >= 41.0 or heatwave_days >= 4:
        heat_stress_level = "Severe"
        heat_stress_score = 88.0
        heat_stress_desc = (
            f"Severe thermal stress ({max_forecast_temp:.1f}°C forecast maximum). "
            "High risk of crop heat injury and moisture loss."
        )

    elif (
        current_temp >= 36.0
        or max_forecast_temp >= 37.0
        or heatwave_days >= 2
    ):
        heat_stress_level = "High"
        heat_stress_score = 65.0
        heat_stress_desc = (
            f"High thermal stress ({heatwave_days} forecast days at or above 36°C). "
            "Monitor crop heat exposure and soil moisture."
        )

    elif current_temp >= 32.5 or max_forecast_temp >= 35.0:
        heat_stress_level = "Moderate"
        heat_stress_score = 35.0
        heat_stress_desc = (
            "Moderate thermal stress potential. Monitor soil moisture and crop condition."
        )

    else:
        heat_stress_level = "Low"
        heat_stress_score = 10.0
        heat_stress_desc = (
            "No significant heat stress indicated by the current and forecast temperatures."
        )

    # 4. Separate Excess Rainfall Stress vs Rainfall Deficit Stress (Fixing Bug 3)
    max_daily_precip = max((d.get("precipitation_sum", 0.0) for d in forecast), default=0.0)
    heavy_rain_days = sum(1 for d in forecast if d.get("precipitation_sum", 0) >= 25.0)
    dry_days_in_forecast = sum(1 for d in forecast if d.get("precipitation_sum", 0.0) <= 0.5)

    # A: Excess Rainfall Stress
    if max_daily_precip >= 65.0 or (seven_day_rain >= normal_7day_rain * 2.5 and seven_day_rain >= 80.0):
        excess_rain_level = "Severe"
        excess_rain_score = 90.0
        excess_rain_desc = f"Flood & waterlogging hazard ({max_daily_precip:.1f}mm/day peak). Clear drainage channels."
    elif max_daily_precip >= 35.0 or heavy_rain_days >= 2 or rainfall_anomaly_pct >= 40.0:
        excess_rain_level = "High"
        excess_rain_score = 65.0
        excess_rain_desc = f"Excess rainfall risk ({seven_day_rain:.1f}mm 7-day total). Heightened risk of root rot."
    elif rainfall_anomaly_pct >= 20.0 or current_precip >= 15.0:
        excess_rain_level = "Moderate"
        excess_rain_score = 35.0
        excess_rain_desc = "Surplus precipitation expected. Delay heavy mechanical operations."
    else:
        excess_rain_level = "Low"
        excess_rain_score = 0.0 if rainfall_anomaly_pct <= 0 else 10.0
        excess_rain_desc = "Precipitation is within non-saturating bounds."

    # B: Rainfall Deficit & Drought Stress
    if rainfall_anomaly_pct <= -50.0 and dry_days_in_forecast >= 5:
        drought_level = "Severe"
        drought_score = 88.0
        drought_desc = f"Critical rainfall deficit ({rainfall_anomaly_pct:.0f}%) with {dry_days_in_forecast}/7 dry days. Prioritize micro-irrigation."
    elif rainfall_anomaly_pct <= -25.0 or (dry_days_in_forecast >= 5 and current_temp >= 33.0):
        drought_level = "High"
        drought_score = 62.0
        drought_desc = f"Moisture deficit ({rainfall_anomaly_pct:.0f}% vs reference). Topsoil dries quickly."
    elif rainfall_anomaly_pct <= -15.0 or current_humidity <= 38.0:
        drought_level = "Moderate"
        drought_score = 32.0
        drought_desc = "Mild moisture deficit. Supplementary irrigation recommended."
    else:
        drought_level = "Low"
        drought_score = 0.0 if rainfall_anomaly_pct >= 0 else 10.0
        drought_desc = "Adequate moisture support for crop hydration."

    # Active Rainfall Stress: represents whichever rainfall stress is currently dominant
    if rainfall_anomaly_pct < 0:
        active_rain_stress = drought_score
        active_rain_stress_type = "Deficit"
    else:
        active_rain_stress = excess_rain_score
        active_rain_stress_type = "Excess"

    # Overall Climate Stress Score (0 - 100)
    climate_stress = clamp(
        (heat_stress_score * 0.35) +
        (active_rain_stress * 0.45) +
        (min(abs(temp_anomaly) * 8.0, 20.0))
    )

    # Composite Climate Anomaly Score (0 - 100)
    temp_component = min(abs(temp_anomaly) * 12.0, 35.0)
    rain_component = min(abs(rainfall_anomaly_pct) * 0.40, 35.0)
    acute_component = max(heat_stress_score, excess_rain_score, drought_score) * 0.30
    composite_anomaly_score = clamp(temp_component + rain_component + acute_component)

    if composite_anomaly_score >= 75:
        anomaly_category = "Extreme"
    elif composite_anomaly_score >= 50:
        anomaly_category = "Very High"
    elif composite_anomaly_score >= 35:
        anomaly_category = "High"
    elif composite_anomaly_score >= 20:
        anomaly_category = "Moderate"
    else:
        anomaly_category = "Low"

    # Determine Dominant Risk (Clean object and string, NEVER raw JSON)
    stresses = [
        ("Drought Stress", drought_score, drought_level),
        ("Excess Rainfall Stress", excess_rain_score, excess_rain_level),
        ("Heat Stress", heat_stress_score, heat_stress_level)
    ]
    stresses.sort(key=lambda x: x[1], reverse=True)
    top_stress = stresses[0]

    dominant_risk = {
        "type": top_stress[0] if top_stress[1] >= 25 else "Normal Conditions",
        "score": round(top_stress[1], 1),
        "severity": top_stress[2] if top_stress[1] >= 25 else "Low",
        "label": f"{top_stress[0]} ({round(top_stress[1])}/100 · {top_stress[2]})" if top_stress[1] >= 25 else "Normal Climate (Low Risk)"
    }

    return {
        "score": round(composite_anomaly_score, 1),
        "level": anomaly_category,
        "temperature_anomaly": temp_anomaly,
        "rainfall_anomaly_percent": rainfall_anomaly_pct,
        "temperature_status": temp_status,
        "rainfall_status": rain_status,
        "climate_stress": round(climate_stress, 1),
        "dominant_risk": dominant_risk,
        "observed": {
            "temperature": current_temp,
            "humidity": current_humidity,
            "precipitation": current_precip,
            "seven_day_rainfall": seven_day_rain
        },
        "reference_normals": {
            "month": normals["month"],
            "normal_temperature": normal_temp,
            "normal_monthly_rainfall": normal_monthly_rain,
            "normal_7day_rainfall": normal_7day_rain,
            "normal_humidity": normals["normal_humidity"],
            "source": normals.get("reference_source", "Regional climatological reference")
        },
        "stress_indicators": {
            "heat_stress": {
                "level": heat_stress_level,
                "score": round(heat_stress_score, 1),
                "description": heat_stress_desc,
                "max_forecast_temp": round(max_forecast_temp, 1),
                "heatwave_days": heatwave_days
            },
            "excess_rainfall": {
                "level": excess_rain_level,
                "score": round(excess_rain_score, 1),
                "description": excess_rain_desc,
                "max_daily_precip": round(max_daily_precip, 1),
                "heavy_rain_days": heavy_rain_days
            },
            "drought": {
                "level": drought_level,
                "score": round(drought_score, 1),
                "description": drought_desc,
                "dry_days_in_forecast": dry_days_in_forecast
            },
            "active_rainfall_stress": {
                "score": round(active_rain_stress, 1),
                "type": active_rain_stress_type
            }
        }
    }


def calculate_crop_failure_risk(climate_anomaly, soil_analysis, crop_dict, forecast_data=None):
    """
    Computes Composite Crop Failure Risk Index (0-100), Crop Vulnerability, and Crop Resilience.
    Explicitly handles exact crop tolerance profiles and forecast consistency.
    """
    crop_name = crop_dict.get("crop", "Bajra")
    crop_score = float(crop_dict.get("score", 75.0))
    stresses = climate_anomaly.get("stress_indicators", {})

    heat_score = stresses.get("heat_stress", {}).get("score", 10.0)
    excess_rain_score = stresses.get("excess_rainfall", {}).get("score", 10.0)
    drought_score = stresses.get("drought", {}).get("score", 10.0)

    # 1. Look up crop stress tolerance profile
    profile = CROP_STRESS_PROFILES.get(crop_name, {
        "heat_tolerance": 70, "rain_tolerance": 50, "drought_tolerance": 60
    })

    # Crop Vulnerability: exposure minus tolerance (scaled 0 - 100)
    heat_vuln = max(0.0, (heat_score - profile["heat_tolerance"])) * 1.5
    rain_vuln = max(0.0, (excess_rain_score - profile["rain_tolerance"])) * 1.5
    drought_vuln = max(0.0, (drought_score - profile["drought_tolerance"])) * 1.5
    crop_vulnerability = clamp(max(heat_vuln, rain_vuln, drought_vuln) + (100.0 - crop_score) * 0.3)

    # Crop Resilience: inverse of vulnerability
    crop_resilience = clamp(100.0 - crop_vulnerability)
    if crop_resilience >= 75.0:
        resilience_level = "Strong"
    elif crop_resilience >= 50.0:
        resilience_level = "Moderate"
    else:
        resilience_level = "Low"

    # Soil stress
    soil_stress = float(soil_analysis.get("soil_stress", 20.0))

    # Climate risk
    climate_risk = float(climate_anomaly.get("score", 30.0))
    climate_stress = float(climate_anomaly.get("climate_stress", 25.0))

    # Composite Failure Risk Index (0 - 100)
    # Weights: Climate Anomaly Risk (40%), Soil Stress (25%), Crop Vulnerability & Incompatibility (35%)
    raw_risk = (
        climate_risk * 0.35 +
        soil_stress * 0.25 +
        crop_vulnerability * 0.25 +
        climate_stress * 0.15
    )
    composite_risk = clamp(round(raw_risk, 1))

    if composite_risk >= 85.0:
        risk_level = "Extreme"
    elif composite_risk >= 70.0:
        risk_level = "Very High"
    elif composite_risk >= 50.0:
        risk_level = "High"
    elif composite_risk >= 30.0:
        risk_level = "Moderate"
    else:
        risk_level = "Low"

    # Identify Risk Drivers
    risk_drivers = []
    if heat_score >= 50:
        risk_drivers.append(f"Heat stress is high ({heat_score:.0f}/100) with crop heat tolerance at {profile['heat_tolerance']}")
    if excess_rain_score >= 50:
        risk_drivers.append(f"Excess precipitation ({excess_rain_score:.0f}/100) threatens root zone saturation")
    if drought_score >= 50:
        risk_drivers.append(f"Rainfall deficit ({drought_score:.0f}/100) exceeds moisture safety thresholds")
    if soil_stress >= 50:
        risk_drivers.append(f"Elevated soil stress ({soil_stress:.0f}/100) limits initial nutrient/water uptake")
    if not risk_drivers:
        risk_drivers.append("Climate and soil conditions are within safe operational limits for this crop")

        # Generate 7-Day Forecast Exposure
    # Includes crop-specific drought exposure without double-counting
    # drought and excess rainfall as separate rainfall hazards.
    forecast_series = []

    if forecast_data and len(forecast_data) > 0:
        for day in forecast_data[:7]:
            t_max = float(day.get("temp_max", 30.0))
            p_sum = float(day.get("precipitation_sum", 0.0))

            # Daily heat exposure
            d_heat = max(
                0.0,
                min(100.0, (t_max - 32.0) * 10.0)
            )

            # Daily excess rainfall exposure
            d_rain = max(
                0.0,
                min(100.0, p_sum * 3.0)
            )

            # Crop-specific drought vulnerability
            d_drought = max(
                0.0,
                min(
                    100.0,
                    (drought_score - profile["drought_tolerance"]) * 1.5
                )
            )

            # Use the dominant rainfall hazard
            d_rainfall = max(d_rain, d_drought)

            day_risk = clamp(
                (composite_risk * 0.6)
                + (d_heat * 0.2)
                + (d_rainfall * 0.2)
            )

            forecast_series.append(round(day_risk, 1))

    else:
        # Generate stable forecast series from composite risk
        forecast_series = [
            round(
                clamp(composite_risk + math.sin(i * 0.8) * 4.0),
                1
            )
            for i in range(7)
        ]

    forecast_lowest = min(forecast_series)
    forecast_peak = max(forecast_series)
    forecast_average = round(sum(forecast_series) / len(forecast_series), 1)

    # 7-day Outlook trend
    if forecast_series[-1] > forecast_series[0] + 5.0:
        risk_outlook = "Elevating over 7-day forecast"
    elif forecast_series[-1] < forecast_series[0] - 5.0:
        risk_outlook = "Easing over 7-day forecast"
    else:
        risk_outlook = "Stable over 7-day forecast"

    # Actionable mitigation steps
    mitigation_actions = []
    if drought_score >= 50:
        mitigation_actions.append("Schedule pre-sowing drip or furrow irrigation to ensure seedbed moisture.")
    if excess_rain_score >= 50:
        mitigation_actions.append("Clear field drainage trenches to prevent stagnant pooling around roots.")
    if heat_score >= 50:
        mitigation_actions.append("Apply organic straw mulching to conserve topsoil moisture and reduce root heat.")
    if not mitigation_actions:
        mitigation_actions.append("Maintain standard agronomic schedule and continue monitoring weather alerts.")

    return {
        "score": composite_risk,
        "crop_failure_risk": composite_risk,
        "risk_level": risk_level,
        "climate_risk": round(climate_risk, 1),
        "soil_risk": round(soil_stress, 1),
        "crop_risk": round(100.0 - crop_score, 1),
        "crop_vulnerability": round(crop_vulnerability, 1),
        "climate_stress": round(climate_stress, 1),
        "crop_resilience": round(crop_resilience, 1),
        "resilience_level": resilience_level,
        "dominant_risk": climate_anomaly.get("dominant_risk", {}),
        "risk_outlook": risk_outlook,
        "forecast_series": forecast_series,
        "forecast_lowest": forecast_lowest,
        "forecast_peak": forecast_peak,
        "forecast_average": forecast_average,
        "risk_drivers": risk_drivers,
        "recommended_actions": mitigation_actions,
        "disclaimer": "This score is a scenario-based decision-support estimate, not a calibrated probability of crop failure."
    }



def adjust_crop_for_climate_stress(crop_name, base_suitability, climate_analysis):
    """
    Adjusts crop suitability using crop-specific climate stress tolerances.
    Tolerance prevents or reduces penalties; it does not award automatic bonuses.
    """
    adjusted_score = base_suitability["score"]
    reasons = list(base_suitability.get("reasons", []))

    stresses = climate_analysis.get("stress_indicators", {})
    heat = stresses.get("heat_stress", {})
    excess_rain = stresses.get("excess_rainfall", {})
    drought = stresses.get("drought", {})

    profile = CROP_STRESS_PROFILES.get(crop_name, {
        "heat_tolerance": 70,
        "rain_tolerance": 50,
        "drought_tolerance": 60
    })

    # Heat stress: penalize only when exposure exceeds crop tolerance.
    heat_score = safe_float(heat.get("score"), 0.0)

    if heat_score > profile["heat_tolerance"]:
        penalty = min(
            25.0,
            (heat_score - profile["heat_tolerance"]) * 0.6
        )
        adjusted_score -= penalty
        reasons.append(
            f"⚠️ Ambient temperature ({heat.get('max_forecast_temp')}°C) "
            f"exceeds crop heat tolerance threshold "
            f"({profile['heat_tolerance']})"
        )

    # Excess rainfall: penalize only when exposure exceeds crop tolerance.
    rain_score = safe_float(excess_rain.get("score"), 0.0)

    if rain_score > profile["rain_tolerance"]:
        penalty = min(
            30.0,
            (rain_score - profile["rain_tolerance"]) * 0.7
        )
        adjusted_score -= penalty
        reasons.append(
            f"⚠️ Excess moisture exceeds drainage tolerance "
            f"({profile['rain_tolerance']}/100)"
        )

    # Drought: penalize only when exposure exceeds crop tolerance.
    drought_score = safe_float(drought.get("score"), 0.0)

    if drought_score > profile["drought_tolerance"]:
        penalty = min(
            30.0,
            (drought_score - profile["drought_tolerance"]) * 0.7
        )
        adjusted_score -= penalty
        reasons.append(
            f"⚠️ Moisture deficit exceeds drought tolerance threshold "
            f"({profile['drought_tolerance']}/100)"
        )

    return {
        **base_suitability,
        "score": round(clamp(adjusted_score), 1),
        "reasons": reasons
    }
