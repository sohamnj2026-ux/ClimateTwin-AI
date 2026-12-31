from services.climate_engine import (
    adjust_crop_for_climate_stress,
    calculate_crop_failure_risk,
)


def test_crop_tolerance_does_not_award_automatic_bonus():
    base_suitability = {
        "score": 70,
        "reasons": []
    }

    climate_analysis = {
        "stress_indicators": {
            "heat_stress": {"score": 50},
            "excess_rainfall": {"score": 20},
            "drought": {"score": 40}
        }
    }

    result = adjust_crop_for_climate_stress(
        "Bajra",
        base_suitability,
        climate_analysis
    )

    assert result["score"] == 70
    assert result["reasons"] == []


def test_crop_stress_above_tolerance_applies_penalty():
    base_suitability = {
        "score": 70,
        "reasons": []
    }

    climate_analysis = {
        "stress_indicators": {
            "heat_stress": {
                "score": 100,
                "max_forecast_temp": 42
            },
            "excess_rainfall": {"score": 0},
            "drought": {"score": 0}
        }
    }

    result = adjust_crop_for_climate_stress(
        "Bajra",
        base_suitability,
        climate_analysis
    )

    assert result["score"] == 64
    assert len(result["reasons"]) == 1
def test_drought_sensitive_crop_has_higher_forecast_risk():
    climate_analysis = {
        "score": 30,
        "climate_stress": 30,
        "stress_indicators": {
            "heat_stress": {"score": 0},
            "excess_rainfall": {"score": 0},
            "drought": {"score": 88}
        }
    }

    soil_analysis = {"soil_stress": 20}

    forecast = [
        {"temp_max": 28, "precipitation_sum": 0}
        for _ in range(7)
    ]

    bajra_result = calculate_crop_failure_risk(
        climate_analysis,
        soil_analysis,
        {"crop": "Bajra", "score": 96},
        forecast
    )

    rice_result = calculate_crop_failure_risk(
        climate_analysis,
        soil_analysis,
        {"crop": "Rice", "score": 96},
        forecast
    )

    assert len(bajra_result["forecast_series"]) == 7
    assert len(rice_result["forecast_series"]) == 7
    assert rice_result["forecast_average"] > bajra_result["forecast_average"]


def test_drought_tolerant_bajra_is_not_given_extra_drought_penalty():
    climate_analysis = {
        "score": 30,
        "climate_stress": 30,
        "stress_indicators": {
            "heat_stress": {"score": 0},
            "excess_rainfall": {"score": 0},
            "drought": {"score": 88}
        }
    }

    soil_analysis = {"soil_stress": 20}

    forecast = [
        {"temp_max": 28, "precipitation_sum": 0}
        for _ in range(7)
    ]

    result = calculate_crop_failure_risk(
        climate_analysis,
        soil_analysis,
        {"crop": "Bajra", "score": 96},
        forecast
    )

    expected = round(result["crop_failure_risk"] * 0.6, 1)

    assert all(
        day_risk == expected
        for day_risk in result["forecast_series"]
    )