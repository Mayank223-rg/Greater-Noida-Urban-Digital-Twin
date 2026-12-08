
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    ROOT / "backend/data/raw/real/pollution/"
    "xkdr_greater_noida_hourly_20261011_20261108.csv"
)

MODEL_DIR = ROOT / "backend/models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

METRICS_FILE = MODEL_DIR / "pollution_pm25_lag_metrics.json"
MODEL_FILE = MODEL_DIR / "pollution_pm25_lag_predictor.joblib"
PREDICTIONS_FILE = (
    ROOT / "backend/data/processed/pollution_features/"
    "pollution_pm25_lag_test_predictions.csv"
)

STATIONS = ["site_1541", "site_5121", "site_100429"]


def metrics(actual, predicted):
    return {
        "MAE": round(float(mean_absolute_error(actual, predicted)), 4),
        "RMSE": round(float(np.sqrt(mean_squared_error(actual, predicted))), 4),
        "R2": round(float(r2_score(actual, predicted)), 4),
    }


print("\nPM2.5 LAG-FEATURE MODEL EXPERIMENT")
print("=" * 65)

# 1. Load CPCB observations

df = pd.read_csv(DATA_FILE)
df = df[df["station_id"].isin(STATIONS)].copy()
df["period_start"] = pd.to_datetime(df["period_start"])
df["mean"] = pd.to_numeric(df["mean"], errors="coerce")

hourly = df.pivot_table(
    index=["station_id", "period_start"],
    columns="parameter_name",
    values="mean",
    aggfunc="mean"
).reset_index()

hourly.columns.name = None
hourly = hourly.sort_values(
    ["station_id", "period_start"]
).reset_index(drop=True)

if "PM2.5" not in hourly.columns:
    raise ValueError("PM2.5 column not found.")

# 2. Create lag and next-hour target features

grouped = hourly.groupby("station_id", sort=False)

for lag in [1, 2, 3]:
    hourly[f"pm25_lag_{lag}"] = grouped["PM2.5"].shift(lag)

hourly["next_timestamp"] = grouped["period_start"].shift(-1)
hourly["next_pm25"] = grouped["PM2.5"].shift(-1)

hourly["next_timestamp"] = pd.to_datetime(hourly["next_timestamp"])

hourly["time_difference"] = (
    hourly["next_timestamp"] - hourly["period_start"]
).dt.total_seconds() / 3600

hourly["hour"] = hourly["period_start"].dt.hour
hourly["day_of_week"] = hourly["period_start"].dt.dayofweek

hourly["hour_sin"] = np.sin(2 * np.pi * hourly["hour"] / 24)
hourly["hour_cos"] = np.cos(2 * np.pi * hourly["hour"] / 24)

data = hourly[
    (hourly["time_difference"] == 1)
    & hourly["PM2.5"].notna()
    & hourly["next_pm25"].notna()
    & hourly["pm25_lag_1"].notna()
    & hourly["pm25_lag_2"].notna()
    & hourly["pm25_lag_3"].notna()
].copy()

print("Valid lagged prediction pairs:", len(data))

if len(data) < 100:
    raise ValueError("Insufficient lagged observations.")

# 3. Features

excluded = {
    "station_id", "period_start", "next_timestamp",
    "next_pm25", "time_difference", "hour", "day_of_week"
}

numeric_features = [
    c for c in data.select_dtypes(include=np.number).columns
    if c not in excluded
]

categorical_features = ["station_id"]
feature_columns = numeric_features + categorical_features

# 4. Chronological station-wise split

data = data.sort_values(
    ["station_id", "period_start"]
).reset_index(drop=True)

data["_position"] = data.groupby("station_id").cumcount()
data["_count"] = data.groupby("station_id")["station_id"].transform("size")
data["_cutoff"] = (data["_count"] * 0.80).astype(int)

train = data[data["_position"] < data["_cutoff"]].copy()
test = data[data["_position"] >= data["_cutoff"]].copy()

X_train = train[feature_columns]
X_test = test[feature_columns]
y_train = train["next_pm25"]
y_test = test["next_pm25"]

print("Training records:", len(train))
print("Testing records:", len(test))

# 5. Preprocessing

preprocessor = ColumnTransformer([
    (
        "numeric",
        SimpleImputer(strategy="median"),
        numeric_features
    ),
    (
        "categorical",
        Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore"))
        ]),
        categorical_features
    )
])

# 6. Train and compare models

models = {
    "Random Forest": RandomForestRegressor(
        n_estimators=300,
        max_features=0.8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    ),
    "HistGradientBoosting": HistGradientBoostingRegressor(
        max_iter=150,
        learning_rate=0.06,
        max_leaf_nodes=15,
        l2_regularization=1.0,
        random_state=42
    )
}

results = {}
trained_models = {}
predictions = {}

baseline = X_test["PM2.5"].to_numpy()
results["Persistence baseline"] = metrics(y_test, baseline)

for name, estimator in models.items():

    print(f"\nTraining {name}...")

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", estimator)
    ])

    model.fit(X_train, y_train)
    pred = model.predict(X_test)

    results[name] = metrics(y_test, pred)
    trained_models[name] = model
    predictions[name] = pred

# 7. Display results

print("\n========== MODEL COMPARISON ==========")

for name, result in results.items():
    print(f"\n{name}:")
    for metric, value in result.items():
        print(f"{metric}: {value}")

# Select model with lowest MAE, but only if it beats persistence.

best_name = min(
    models.keys(),
    key=lambda name: results[name]["MAE"]
)

if results[best_name]["MAE"] < results["Persistence baseline"]["MAE"]:
    selected_name = best_name
    selected_model = trained_models[best_name]
    selected_predictions = predictions[best_name]
else:
    selected_name = "Persistence baseline"
    selected_model = None
    selected_predictions = baseline

print("\nSELECTED MODEL:", selected_name)

# 8. Save predictions

output = test[
    ["station_id", "period_start", "PM2.5",
     "pm25_lag_1", "pm25_lag_2", "pm25_lag_3", "next_pm25"]
].copy()

output["predicted_next_pm25"] = selected_predictions
output["persistence_baseline"] = baseline

output.to_csv(PREDICTIONS_FILE, index=False)

# 9. Save model if it beats baseline

if selected_model is not None:

    joblib.dump({
        "model": selected_model,
        "feature_columns": feature_columns,
        "numeric_features": numeric_features,
        "categorical_features": categorical_features,
        "target": "next_pm25",
        "prediction_horizon_hours": 1,
        "model_name": selected_name,
        "training_stations": STATIONS,
        "lag_hours": [1, 2, 3]
    }, MODEL_FILE)

    model_path = str(MODEL_FILE)

else:
    model_path = None
    print("\nNo trained model beat persistence. Existing model retained.")

# 10. Save metrics

report = {
    "project": "Greater Noida Urban Digital Twin",
    "target": "Next-hour PM2.5",
    "unit": "ug/m3",
    "split": "Chronological station-wise 80/20",
    "training_records": len(train),
    "testing_records": len(test),
    "stations": STATIONS,
    "lag_features": [1, 2, 3],
    "results": results,
    "selected_model": selected_name,
    "saved_model": model_path
}

with open(METRICS_FILE, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4)

print("\nSAVED OUTPUTS")
print("Metrics:", METRICS_FILE)
print("Predictions:", PREDICTIONS_FILE)
print("Model:", model_path)
print("\nLAG-FEATURE EXPERIMENT COMPLETED")
