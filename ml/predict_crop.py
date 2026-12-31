import os
import joblib
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "saved_models", "crop_recommendation_model.pkl")

model = joblib.load(MODEL_PATH)

data = pd.DataFrame([{
    "N": 90,
    "P": 42,
    "K": 43,
    "temperature": 25.6,
    "humidity": 80.0,
    "ph": 6.5,
    "rainfall": 200.0
}])

prediction = model.predict(data)[0]
probabilities = model.predict_proba(data)[0]

results = pd.DataFrame({
    "crop": model.classes_,
    "probability": probabilities
}).sort_values("probability", ascending=False)

print("\nInput:")
print(data.to_string(index=False))

print("\nRecommended Crop:")
print(prediction)

print("\nTop 5 Recommendations:")
for _, row in results.head(5).iterrows():
    print(f"{row['crop']}: {row['probability'] * 100:.2f}%")