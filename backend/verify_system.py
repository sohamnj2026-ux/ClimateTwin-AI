import sys
import app

client = app.app.test_client()

print("--- 1. TESTING LIVE WEATHER & ANOMALY ENGINE ---")
for state in ["Maharashtra", "Punjab", "Rajasthan", "Karnataka"]:
    res = client.get(f"/api/weather?location={state}")
    assert res.status_code == 200, f"Weather failed for {state}"
    data = res.get_json()
    w = data["weather"]
    a = data["climate_anomaly"]
    print(
        f"[{state}] Temp: {w['current']['temperature']}°C | "
        f"Rain: {w['seven_day_rainfall']}mm | "
        f"Anomaly: {a['level']} (score: {a['score']}) | "
        f"Heat: {a['stress_indicators']['heat_stress']['level']} | "
        f"Drought: {a['stress_indicators']['drought']['level']}"
    )

print("\n--- 2. TESTING DASHBOARD INTEGRATION ---")
dash_res = client.get("/api/dashboard?location=Punjab")
assert dash_res.status_code == 200
dash = dash_res.get_json()["dashboard"]
print(f"Location: {dash['location']}")
print(f"Recommended Crop: {dash['best_crop']['crop']} (Suitability: {dash['best_crop']['score']})")
print(f"Failure Risk: {dash['risk']['risk_level']} ({dash['risk']['crop_failure_risk']}/100)")
print(f"ML Crop Prediction: {dash['ml_prediction']['prediction']} (Confidence: {dash['ml_prediction']['confidence']}%)")
print(f"Action plan items: {len(dash['action_plan'])}")

print("\n--- 3. TESTING WHAT-IF SIMULATOR ---")
whatif_res = client.post("/api/what-if", json={
    "temperature_change": 2.5,
    "rainfall_change_percent": -30
})
assert whatif_res.status_code == 200
whatif = whatif_res.get_json()
print(f"Modified Scenario: +2.5°C temp, -30% rain")
print(f"Best Crop: {whatif['best_crop']['crop']} (Suitability: {whatif['best_crop']['score']})")

print("\n--- 4. TESTING ML CROP PREDICTION ENDPOINT ---")
ml_res = client.post("/api/ml-crop-prediction", json={
    "climate": {"temperature": 32, "humidity": 60, "rainfall": 150},
    "soil": {"nitrogen": 80, "phosphorus": 40, "potassium": 40, "ph": 6.5}
})
assert ml_res.status_code == 200
print("ML Top Prediction:", ml_res.get_json()["prediction"]["prediction"])
print("Top 3 ranked crops:")
for p in ml_res.get_json()["prediction"]["top_predictions"][:3]:
    print(f" - {p['crop']}: {p['probability']}%")

print("\n>>> ALL CLIMATETWIN-AI VERIFICATION CHECKS PASSED! <<<")
