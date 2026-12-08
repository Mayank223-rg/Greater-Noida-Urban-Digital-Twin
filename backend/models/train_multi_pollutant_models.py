
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# --------------------------------------------------
# PATHS AND CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    ROOT / "backend" / "data" / "raw" / "real"
    / "pollution" / "greater_noida_pollution_hourly.csv"
)

OUTPUT_DIR = ROOT / "backend" / "models" / "pollution_multi"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

COVERAGE_THRESHOLD = 75
RANDOM_STATE = 42

POLLUTANTS = ["co", "no2", "pm10", "pm25", "so2"]

LAGS = [1, 2, 3, 6, 12, 24]

# --------------------------------------------------
# METRIC FUNCTION
# --------------------------------------------------

def calculate_metrics(actual, predicted):
    return {
        "MAE": round(float(mean_absolute_error(actual, predicted)), 4),
        "RMSE": round(float(np.sqrt(mean_squared_error(actual, predicted))), 4),
        "R2": round(float(r2_score(actual, predicted)), 4)
    }


# --------------------------------------------------
# LOAD AND CLEAN DATA
# --------------------------------------------------

print("\n" + "=" * 72)
print("GREATER NOIDA - MULTI-POLLUTANT MODEL TRAINING")
print("=" * 72)

df = pd.read_csv(DATA_FILE)

df["time"] = (
    pd.to_datetime(df["period_end_local"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

df["value"] = pd.to_numeric(df["value"], errors="coerce")
df["coverage_percent"] = pd.to_numeric(
    df["coverage_percent"], errors="coerce"
)

df = df[
    df["pollutant"].isin(POLLUTANTS)
    & df["value"].notna()
    & df["time"].notna()
    & (df["coverage_percent"] >= COVERAGE_THRESHOLD)
].copy()

df = df.sort_values("time")

# --------------------------------------------------
# TRAINING LOOP
# --------------------------------------------------

all_results = []

for (station, pollutant), group in df.groupby(
    ["station", "pollutant"]
):

    print("\n" + "-" * 72)
    print(f"STATION: {station} | POLLUTANT: {pollutant.upper()}")
    print("-" * 72)

    group = group.sort_values("time")

    # Create a complete hourly timeline.
    # Missing hours remain NaN; they are NOT interpolated.
    series = group.set_index("time")["value"]

    full_index = pd.date_range(
        start=series.index.min().floor("h"),
        end=series.index.max().floor("h"),
        freq="h"
    )

    series = series.reindex(full_index)
    series.index.name = "time"

    data = pd.DataFrame(index=series.index)

    # Current measurement and historical lag features
    data["current_value"] = series

    for lag in LAGS:
        data[f"lag_{lag}"] = series.shift(lag)

    # Historical rolling averages, using current and past values only
    for window in [3, 6, 24]:
        data[f"rolling_mean_{window}"] = (
            series.rolling(window=window, min_periods=window).mean()
        )

    # Time features
    hour = data.index.hour
    day = data.index.dayofweek

    data["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    data["hour_cos"] = np.cos(2 * np.pi * hour / 24)

    data["day_sin"] = np.sin(2 * np.pi * day / 7)
    data["day_cos"] = np.cos(2 * np.pi * day / 7)

    # One-hour-ahead prediction target
    data["target"] = series.shift(-1)

    # Remove rows with missing features or target.
    data = data.replace([np.inf, -np.inf], np.nan).dropna()

    feature_columns = [
        col for col in data.columns if col != "target"
    ]

    X = data[feature_columns]
    y = data["target"]

    if len(data) < 500:
        print(f"SKIPPED: Only {len(data)} usable samples.")
        continue

    # Chronological split: 70% train, 15% validation, 15% test
    train_end = int(len(data) * 0.70)
    validation_end = int(len(data) * 0.85)

    X_train = X.iloc[:train_end]
    y_train = y.iloc[:train_end]

    X_val = X.iloc[train_end:validation_end]
    y_val = y.iloc[train_end:validation_end]

    X_train_val = X.iloc[:validation_end]
    y_train_val = y.iloc[:validation_end]

    X_test = X.iloc[validation_end:]
    y_test = y.iloc[validation_end:]

    if min(len(X_train), len(X_val), len(X_test)) == 0:
        print("SKIPPED: Insufficient chronological split.")
        continue

    # Initial model for validation
    model = RandomForestRegressor(
        n_estimators=300,
        max_depth=18,
        min_samples_leaf=2,
        max_features=0.8,
        random_state=RANDOM_STATE,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    val_predictions = model.predict(X_val)
    validation_metrics = calculate_metrics(y_val, val_predictions)

    # Refit using training + validation data
    final_model = RandomForestRegressor(
        n_estimators=300,
        max_depth=18,
        min_samples_leaf=2,
        max_features=0.8,
        random_state=RANDOM_STATE,
        n_jobs=-1
    )

    final_model.fit(X_train_val, y_train_val)

    # Final unseen test evaluation
    predictions = final_model.predict(X_test)

    rf_metrics = calculate_metrics(y_test, predictions)

    # Persistence baseline: next hour = current hour
    baseline_predictions = X_test["current_value"].to_numpy()

    baseline_metrics = calculate_metrics(
        y_test,
        baseline_predictions
    )

    improvement = (
        (baseline_metrics["MAE"] - rf_metrics["MAE"])
        / baseline_metrics["MAE"] * 100
        if baseline_metrics["MAE"] > 0 else 0
    )

    # --------------------------------------------------
    # SAVE MODEL
    # --------------------------------------------------

    station_slug = station.lower().replace(" ", "_")
    model_name = f"{station_slug}_{pollutant}_1h.joblib"

    model_package = {
        "model": final_model,
        "feature_columns": feature_columns,
        "station": station,
        "pollutant": pollutant,
        "target": "next_hour_value",
        "prediction_horizon_seconds": 3600,
        "coverage_threshold": COVERAGE_THRESHOLD,
        "model_name": "Random Forest Regressor",
        "unit": group["unit"].mode().iloc[0]
    }

    joblib.dump(
        model_package,
        OUTPUT_DIR / model_name
    )

    # Save test predictions for later analysis
    prediction_output = pd.DataFrame({
        "timestamp": X_test.index,
        "actual": y_test.to_numpy(),
        "random_forest_prediction": predictions,
        "persistence_prediction": baseline_predictions
    })

    prediction_output.to_csv(
        OUTPUT_DIR / f"{station_slug}_{pollutant}_test_predictions.csv",
        index=False
    )

    result = {
        "station": station,
        "pollutant": pollutant,
        "unit": model_package["unit"],
        "usable_samples": len(data),
        "training_samples": len(X_train),
        "validation_samples": len(X_val),
        "test_samples": len(X_test),
        "validation_MAE": validation_metrics["MAE"],
        "random_forest": rf_metrics,
        "persistence_baseline": baseline_metrics,
        "MAE_improvement_percentage": round(improvement, 2),
        "model_file": model_name
    }

    all_results.append(result)

    print(f"Usable samples       : {len(data)}")
    print(f"Training samples     : {len(X_train)}")
    print(f"Validation samples   : {len(X_val)}")
    print(f"Test samples         : {len(X_test)}")

    print("\nRANDOM FOREST:")
    print(rf_metrics)

    print("\nPERSISTENCE BASELINE:")
    print(baseline_metrics)

    print(f"\nMAE improvement: {improvement:.2f}%")
    print(f"Saved model: {model_name}")


# --------------------------------------------------
# SAVE FINAL EVALUATION REPORT
# --------------------------------------------------

report_file = OUTPUT_DIR / "pollution_multi_model_evaluation.json"

with open(report_file, "w") as file:
    json.dump(all_results, file, indent=4)

if all_results:
    pd.DataFrame([
        {
            "station": r["station"],
            "pollutant": r["pollutant"],
            "samples": r["usable_samples"],
            "test_samples": r["test_samples"],
            "RF_MAE": r["random_forest"]["MAE"],
            "RF_RMSE": r["random_forest"]["RMSE"],
            "RF_R2": r["random_forest"]["R2"],
            "Baseline_MAE": r["persistence_baseline"]["MAE"],
            "MAE_improvement_percent": r["MAE_improvement_percentage"]
        }
        for r in all_results
    ]).to_csv(
        OUTPUT_DIR / "pollution_multi_model_evaluation.csv",
        index=False
    )

print("\n" + "=" * 72)
print("POLLUTION MODEL TRAINING COMPLETED")
print("=" * 72)

print(f"Successfully trained models: {len(all_results)} / 10")
print(f"Model directory: {OUTPUT_DIR}")
print(f"Evaluation report: {report_file}")
