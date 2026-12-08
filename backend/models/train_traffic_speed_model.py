
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_traffic_ml.csv"
)

MODEL_DIR = ROOT / "backend/models"
MODEL_FILE = MODEL_DIR / "traffic_speed_predictor.joblib"
METRICS_FILE = MODEL_DIR / "traffic_speed_metrics.json"
PREDICTIONS_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "traffic_speed_test_predictions.csv"
)
IMPORTANCE_FILE = MODEL_DIR / "traffic_feature_importance.csv"

MODEL_DIR.mkdir(parents=True, exist_ok=True)


def calculate_metrics(actual, predicted):
    return {
        "MAE": round(float(mean_absolute_error(actual, predicted)), 4),
        "RMSE": round(float(np.sqrt(mean_squared_error(actual, predicted))), 4),
        "R2": round(float(r2_score(actual, predicted)), 4),
    }


def evaluate_split(data, train_idx, test_idx, split_name):

    X_train = data.iloc[train_idx][FEATURES]
    X_test = data.iloc[test_idx][FEATURES]

    y_train = data.iloc[train_idx]["next_speed_kmh"]
    y_test = data.iloc[test_idx]["next_speed_kmh"]

    model = Pipeline([
        ("preprocessor", ColumnTransformer([
            ("categorical",
             OneHotEncoder(handle_unknown="ignore"),
             CATEGORICAL),
            ("numeric", "passthrough", NUMERIC),
        ])),
        ("regressor", RandomForestRegressor(
            n_estimators=300,
            max_features=0.8,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )),
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    baseline = X_test["speed_kmh"].to_numpy()

    return model, {
        "split": split_name,
        "training_records": len(train_idx),
        "testing_records": len(test_idx),
        "random_forest": calculate_metrics(y_test, predictions),
        "persistence_baseline": calculate_metrics(y_test, baseline),
    }, (X_test, y_test, predictions, baseline)


# ------------------------------------------------------------
# LOAD AND PREPARE DATA
# ------------------------------------------------------------

print("\nTRAFFIC SPEED PREDICTION MODEL")
print("=" * 65)

columns = [
    "timestamp_seconds", "id", "area_name",
    "road_length_m", "speed_limit_mps", "lane_count",
    "distance_from_area_m", "traffic_observed",
    "speed_kmh", "flow", "density", "occupancy",
    "waitingTime", "timeLoss",
]

df = pd.read_csv(DATA_FILE, usecols=columns)

df = df.sort_values(
    ["id", "timestamp_seconds"]
).copy()

grouped = df.groupby("id", sort=False)

df["next_timestamp"] = grouped["timestamp_seconds"].shift(-1)
df["next_speed_kmh"] = grouped["speed_kmh"].shift(-1)
df["next_observed"] = grouped["traffic_observed"].shift(-1)

data = df[
    (df["traffic_observed"] == 1)
    & (df["next_observed"] == 1)
    & ((df["next_timestamp"] - df["timestamp_seconds"]) == 300)
    & df["speed_kmh"].notna()
    & df["next_speed_kmh"].notna()
].copy()

data["hour"] = (
    (data["timestamp_seconds"] // 3600) % 24
).astype(int)

data["minute"] = (
    (data["timestamp_seconds"] % 3600) // 60
).astype(int)

NUMERIC = [
    "speed_kmh", "flow", "density", "occupancy",
    "waitingTime", "timeLoss", "hour", "minute",
    "road_length_m", "speed_limit_mps",
    "lane_count", "distance_from_area_m",
]

CATEGORICAL = ["area_name"]
FEATURES = NUMERIC + CATEGORICAL

data = data.dropna(
    subset=FEATURES + ["next_speed_kmh"]
).copy()

data = data.sort_values("timestamp_seconds").reset_index(drop=True)

print("Loaded traffic records:", len(df))
print("Valid five-minute pairs:", len(data))
print("Unique roads:", data["id"].nunique())


# ------------------------------------------------------------
# 1. ROAD-WISE GENERALIZATION EVALUATION
# ------------------------------------------------------------

print("\nROAD-WISE EVALUATION")

splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.20,
    random_state=42,
)

train_idx, test_idx = next(
    splitter.split(
        data[FEATURES],
        data["next_speed_kmh"],
        groups=data["id"],
    )
)

train_roads = set(data.iloc[train_idx]["id"])
test_roads = set(data.iloc[test_idx]["id"])

assert train_roads.isdisjoint(test_roads)

road_model, road_metrics, road_output = evaluate_split(
    data, train_idx, test_idx, "road_wise"
)

print(json.dumps(road_metrics, indent=2))


# ------------------------------------------------------------
# 2. CHRONOLOGICAL EVALUATION
# ------------------------------------------------------------

print("\nCHRONOLOGICAL EVALUATION")

cutoff = int(len(data) * 0.80)

chron_train = np.arange(cutoff)
chron_test = np.arange(cutoff, len(data))

if len(chron_train) == 0 or len(chron_test) == 0:
    raise ValueError("Insufficient records for chronological evaluation.")

chron_model, chron_metrics, chron_output = evaluate_split(
    data, chron_train, chron_test, "chronological"
)

print(json.dumps(chron_metrics, indent=2))


# ------------------------------------------------------------
# 3. FEATURE IMPORTANCE
# ------------------------------------------------------------

print("\nEXTRACTING FEATURE IMPORTANCE")

preprocessor = road_model.named_steps["preprocessor"]
regressor = road_model.named_steps["regressor"]

feature_names = preprocessor.get_feature_names_out()

importance = pd.DataFrame({
    "feature": feature_names,
    "importance": regressor.feature_importances_,
}).sort_values("importance", ascending=False)

importance.to_csv(IMPORTANCE_FILE, index=False)

print(importance.head(15).to_string(index=False))


# ------------------------------------------------------------
# 4. SAVE ROAD-WISE TEST PREDICTIONS
# ------------------------------------------------------------

X_test, y_test, predictions, baseline = road_output

test_output = data.iloc[test_idx][
    ["id", "area_name", "timestamp_seconds"]
].copy()

test_output["actual_next_speed_kmh"] = y_test.to_numpy()
test_output["predicted_next_speed_kmh"] = predictions
test_output["persistence_baseline_kmh"] = baseline

test_output.to_csv(PREDICTIONS_FILE, index=False)


# ------------------------------------------------------------
# 5. SAVE MODEL AND METRICS
# ------------------------------------------------------------

joblib.dump({
    "model": road_model,
    "feature_columns": FEATURES,
    "numeric_features": NUMERIC,
    "categorical_features": CATEGORICAL,
    "target": "next_speed_kmh",
    "prediction_horizon_seconds": 300,
    "model_name": "Random Forest Regressor",
}, MODEL_FILE)

metrics = {
    "project": "Greater Noida Urban Digital Twin",
    "target": "Next five-minute traffic speed (km/h)",
    "model": "Random Forest Regressor",
    "prediction_horizon_seconds": 300,
    "dataset": DATA_FILE.name,
    "random_state": 42,
    "valid_prediction_pairs": len(data),
    "road_wise_evaluation": road_metrics,
    "chronological_evaluation": chron_metrics,
    "road_overlap": len(train_roads.intersection(test_roads)),
    "feature_importance_file": IMPORTANCE_FILE.name,
}

with open(METRICS_FILE, "w", encoding="utf-8") as f:
    json.dump(metrics, f, indent=4)

print("\nSAVED OUTPUTS")
print("Model:", MODEL_FILE)
print("Metrics:", METRICS_FILE)
print("Predictions:", PREDICTIONS_FILE)
print("Feature importance:", IMPORTANCE_FILE)

print("\nTRAFFIC MODEL TRAINING COMPLETED")
