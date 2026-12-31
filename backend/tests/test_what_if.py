
import app as climate_app


def configure_what_if_mocks(monkeypatch):
    baseline_weather = {
        "success": True,
        "location": "Pune",
        "current": {
            "temperature": 28.5,
            "humidity": 65
        },
        "forecast": [
            {
                "date": f"2026-12-{25 + index}",
                "temp_max": 32,
                "temp_min": 21,
                "precipitation_sum": 0,
                "precipitation_probability": 40
            }
            for index in range(5)
        ],
        "seven_day_rainfall": 0
    }

    climate_result = {
        "reference_normals": {
            "normal_temperature": 27
        },
        "dominant_risk": {
            "name": "Drought Stress",
            "score": 40
        },
        "stress_indicators": {
            "heat_stress": {"score": 0},
            "excess_rainfall": {"score": 0},
            "drought": {"score": 0}
        }
    }

    risk_result = {
        "crop_failure_risk": 30,
        "risk_level": "Moderate",
        "resilience_level": "Moderate",
        "forecast_series": [],
        "forecast_lowest": 25,
        "forecast_peak": 35,
        "forecast_average": 30
    }

    monkeypatch.setattr(
        climate_app,
        "analyze_climate_variability",
        lambda weather, location: climate_result
    )

    monkeypatch.setattr(
        climate_app,
        "analyze_soil",
        lambda soil: {
            "moisture": 55,
            "ph": 6.7,
            "soil_type": "Loamy"
        }
    )

    monkeypatch.setattr(
        climate_app,
        "calculate_crop_suitability",
        lambda crop, climate, soil, season: {
            "crop": crop,
            "score": 70,
            "reasons": []
        }
    )

    monkeypatch.setattr(
        climate_app,
        "adjust_crop_for_climate_stress",
        lambda crop, result, analysis: result
    )

    monkeypatch.setattr(
        climate_app,
        "calculate_crop_failure_risk",
        lambda *args: risk_result
    )

    monkeypatch.setattr(
        climate_app,
        "generate_action_plan",
        lambda *args: []
    )

    monkeypatch.setattr(
        climate_app,
        "predict_ml_crop",
        lambda *args: {"prediction": "bajra"}
    )

    return baseline_weather


def test_what_if_reuses_submitted_live_weather(monkeypatch):
    weather_fetch_called = False

    def unexpected_weather_fetch(location):
        nonlocal weather_fetch_called
        weather_fetch_called = True
        raise AssertionError(
            "Should reuse submitted baseline weather"
        )

    baseline_weather = {
        "success": True,
        "location": "Pune",
        "current": {
            "temperature": 28.5,
            "humidity": 65
        },
        "forecast": [
            {
                "date": "2026-12-25",
                "temp_max": 32,
                "temp_min": 21,
                "precipitation_sum": 10,
                "precipitation_probability": 40
            }
        ],
        "seven_day_rainfall": 25
    }

    configure_what_if_mocks(monkeypatch)

    monkeypatch.setattr(
        climate_app,
        "get_weather",
        unexpected_weather_fetch
    )

    response = climate_app.app.test_client().post(
        "/api/what-if",
        json={
            "location": "Pune",
            "season": "Kharif",
            "soil": {},
            "baseline_weather": baseline_weather,
            "rainfall_change": 0,
            "temperature_change": 0
        }
    )

    assert response.status_code == 200

    result = response.get_json()
    scenario = result["scenario"]

    assert result["success"] is True
    assert scenario["baseline_temperature"] == 28.5
    assert scenario["baseline_rainfall"] == 25
    assert scenario["modified_temperature"] == 28.5
    assert scenario["modified_rainfall"] == 25
    assert scenario["rainfall_addition_mm"] == 0
    assert weather_fetch_called is False


def test_what_if_heavy_rain_works_with_zero_baseline(monkeypatch):
    baseline_weather = configure_what_if_mocks(monkeypatch)

    captured_weather = {}
    original_analyzer = climate_app.analyze_climate_variability

    def capture_modified_weather(weather, location):
        if not captured_weather:
            captured_weather.update(weather)

        return original_analyzer(weather, location)

    monkeypatch.setattr(
        climate_app,
        "analyze_climate_variability",
        capture_modified_weather
    )

    response = climate_app.app.test_client().post(
        "/api/what-if",
        json={
            "location": "Pune",
            "season": "Kharif",
            "soil": {},
            "baseline_weather": baseline_weather,
            "rainfall_change": 50,
            "rainfall_addition_mm": 20,
            "temperature_change": 1
        }
    )

    assert response.status_code == 200

    result = response.get_json()
    scenario = result["scenario"]

    assert result["success"] is True
    assert scenario["baseline_rainfall"] == 0
    assert scenario["rainfall_addition_mm"] == 20
    assert scenario["modified_rainfall"] == 20

    modified_forecast = captured_weather["forecast"]

    assert len(modified_forecast) == 5

    daily_rainfall_total = sum(
        day["precipitation_sum"]
        for day in modified_forecast
    )

    assert round(daily_rainfall_total, 1) == 20

    for day in modified_forecast:
        assert day["precipitation_sum"] == 4.0


def test_what_if_caps_additional_rainfall_at_100_mm(monkeypatch):
    baseline_weather = configure_what_if_mocks(monkeypatch)

    response = climate_app.app.test_client().post(
        "/api/what-if",
        json={
            "location": "Pune",
            "season": "Kharif",
            "soil": {},
            "baseline_weather": baseline_weather,
            "rainfall_change": 0,
            "rainfall_addition_mm": 999,
            "temperature_change": 0
        }
    )

    assert response.status_code == 200

    result = response.get_json()
    scenario = result["scenario"]

    assert result["success"] is True
    assert scenario["rainfall_addition_mm"] == 100
    assert scenario["modified_rainfall"] == 100
