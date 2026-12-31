
import os
import json
import hashlib
import platform
from pathlib import Path
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


# --------------------------------------------------
# PATHS AND CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "Crop_recommendation.csv"

# Train into a NEW directory.
# The existing production model remains untouched.
MODEL_DIR = BASE_DIR / "saved_models_v2"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "ph",
    "rainfall"
]

TARGET = "label"

TEST_SIZE = 0.20
RANDOM_STATE = 42
N_ESTIMATORS = 300


# --------------------------------------------------
# DATASET VALIDATION
# --------------------------------------------------

print("\n========== CLIMATETWIN ML TRAINING ==========")

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATA_PATH}"
    )

print("\nLoading dataset...")

df = pd.read_csv(DATA_PATH)

required_columns = FEATURES + [TARGET]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

df = df[required_columns].copy()

if df.empty:
    raise ValueError("Dataset is empty.")

df[FEATURES] = df[FEATURES].apply(
    pd.to_numeric,
    errors="coerce"
)

if df[FEATURES].isnull().any().any():
    raise ValueError(
        "Dataset contains missing or non-numeric feature values."
    )

if not np.isfinite(df[FEATURES].to_numpy()).all():
    raise ValueError(
        "Dataset contains infinite feature values."
    )

if df[TARGET].isnull().any():
    raise ValueError(
        "Dataset contains missing crop labels."
    )

df[TARGET] = df[TARGET].astype(str).str.strip()

if (df[TARGET] == "").any():
    raise ValueError(
        "Dataset contains empty crop labels."
    )

duplicate_count = int(df.duplicated().sum())

print("Dataset rows:", len(df))
print("Dataset columns:", len(df.columns))
print("Duplicate rows:", duplicate_count)

if duplicate_count:
    print("WARNING: Duplicate rows detected.")

class_counts = df[TARGET].value_counts()

if len(class_counts) < 2:
    raise ValueError(
        "At least two crop classes are required."
    )

if class_counts.min() < 2:
    raise ValueError(
        "Every crop class must contain at least two samples."
    )

print("Number of crop classes:", len(class_counts))
print("\nCrop distribution:")
print(class_counts.to_string())


# --------------------------------------------------
# DATASET FINGERPRINT
# --------------------------------------------------

dataset_hash = hashlib.sha256(
    DATA_PATH.read_bytes()
).hexdigest()


# --------------------------------------------------
# TRAIN / TEST SPLIT
# --------------------------------------------------

X = df[FEATURES]
y = df[TARGET]

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=TEST_SIZE,
    random_state=RANDOM_STATE,
    stratify=y
)

print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))


# --------------------------------------------------
# MODEL TRAINING
# --------------------------------------------------

model = RandomForestClassifier(
    n_estimators=N_ESTIMATORS,
    random_state=RANDOM_STATE,
    n_jobs=-1
)

print("\nTraining Random Forest...")

model.fit(X_train, y_train)

print("Training completed.")


# --------------------------------------------------
# MODEL EVALUATION
# --------------------------------------------------

y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

report = classification_report(
    y_test,
    y_pred,
    output_dict=True,
    zero_division=0
)

confusion = confusion_matrix(
    y_test,
    y_pred,
    labels=model.classes_
)

print("\n========== EVALUATION ==========")

print(f"Holdout accuracy: {accuracy * 100:.2f}%")

print("\nClassification report:")

print(
    classification_report(
        y_test,
        y_pred,
        zero_division=0
    )
)


# --------------------------------------------------
# FEATURE IMPORTANCE
# --------------------------------------------------

importance = pd.DataFrame({
    "feature": FEATURES,
    "importance": model.feature_importances_
}).sort_values(
    by="importance",
    ascending=False
)

print("\nFeature importance:")
print(importance.to_string(index=False))


# --------------------------------------------------
# SAVE MODEL ARTIFACTS
# --------------------------------------------------

model_path = MODEL_DIR / "crop_recommendation_model.pkl"

joblib.dump(model, model_path)

joblib.dump(
    FEATURES,
    MODEL_DIR / "feature_names.pkl"
)

joblib.dump(
    sorted(y.unique().tolist()),
    MODEL_DIR / "crop_names.pkl"
)

importance.to_csv(
    MODEL_DIR / "feature_importance.csv",
    index=False
)


# --------------------------------------------------
# SAVE EVALUATION METRICS
# --------------------------------------------------

evaluation = {
    "accuracy": float(accuracy),
    "accuracy_percent": round(float(accuracy) * 100, 4),
    "classification_report": report,
    "confusion_matrix": confusion.tolist(),
    "class_labels": [str(c) for c in model.classes_],
    "evaluation_method": "Stratified 80/20 holdout split",
    "random_state": RANDOM_STATE,
    "test_samples": int(len(X_test))
}

with open(
    MODEL_DIR / "evaluation_metrics.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(evaluation, file, indent=4)


# --------------------------------------------------
# SAVE MODEL METADATA
# --------------------------------------------------

metadata = {
    "model_name": "Random Forest Classifier",
    "estimators": N_ESTIMATORS,
    "features": FEATURES,
    "number_of_features": len(FEATURES),
    "crop_classes": sorted(y.unique().tolist()),
    "number_of_classes": int(y.nunique()),
    "dataset": DATA_PATH.name,
    "dataset_sha256": dataset_hash,
    "dataset_rows": int(len(df)),
    "training_samples": int(len(X_train)),
    "testing_samples": int(len(X_test)),
    "duplicate_rows": duplicate_count,
    "class_distribution": {
        str(k): int(v)
        for k, v in class_counts.items()
    },
    "test_size": TEST_SIZE,
    "random_state": RANDOM_STATE,
    "holdout_accuracy": float(accuracy),
    "evaluation_status": "completed",
    "trained_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "python_version": platform.python_version(),
    "pandas_version": pd.__version__,
    "numpy_version": np.__version__,
    "scikit_learn_version": sklearn.__version__
}

with open(
    MODEL_DIR / "model_metadata.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(metadata, file, indent=4)


# --------------------------------------------------
# COMPLETION
# --------------------------------------------------

print("\n========== TRAINING COMPLETED ==========")

print("Model directory:", MODEL_DIR)
print("Model:", model_path)
print("Accuracy:", f"{accuracy * 100:.2f}%")
print("Features:", len(FEATURES))
print("Crop classes:", len(model.classes_))

print("\nSaved artifacts:")
for artifact in sorted(MODEL_DIR.iterdir()):
    if artifact.is_file():
        print(f" - {artifact.name}")

print("\nExisting saved_models directory was not modified.")
