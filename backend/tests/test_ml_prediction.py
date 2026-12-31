
import app as climate_app


def valid_payload():
    return {
        "climate": {
            "temperature": 26.6,
            "humidity": 65,
            "rainfall": 80
        },
        "soil": {
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "ph": 6.5
        }
    }


def test_ml_prediction_success(monkeypatch):
    monkeypatch.setattr(
        climate_app,
        "predict_ml_crop",
        lambda climate, soil: {
            "prediction": "maize",
            "confidence": 29.3,
            "top_predictions": [
                {"crop": "maize", "probability": 29.3},
                {"crop": "coffee", "probability": 29.0}
            ],
            "input": {},
            "model": "Random Forest (300 estimators)",
            "model_status": "loaded"
        }
    )

    response = climate_app.app.test_client().post(
        "/api/ml-crop-prediction",
        json=valid_payload()
    )

    assert response.status_code == 200
    data = response.get_json()

    assert data["success"] is True
    assert data["prediction"]["prediction"] == "maize"
    assert data["prediction"]["model_status"] == "loaded"


def test_ml_prediction_unavailable_returns_no_fake_crop(monkeypatch):
    monkeypatch.setattr(climate_app, "crop_model", None)
    monkeypatch.setattr(
        climate_app,
        "model_error",
        "Test model unavailable"
    )

    response = climate_app.app.test_client().post(
        "/api/ml-crop-prediction",
        json=valid_payload()
    )

    assert response.status_code == 503
    data = response.get_json()

    assert data["success"] is False
    assert data["prediction"]["prediction"] is None
    assert data["prediction"]["confidence"] is None
    assert data["prediction"]["top_predictions"] == []
    assert data["prediction"]["model_status"] == "unavailable"


def test_ml_prediction_rejects_missing_rainfall():
    payload = valid_payload()
    del payload["climate"]["rainfall"]

    response = climate_app.app.test_client().post(
        "/api/ml-crop-prediction",
        json=payload
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False
