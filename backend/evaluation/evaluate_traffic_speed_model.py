
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[2]

MODEL_FILE = ROOT / "backend/models/traffic_speed_predictor.joblib"
PREDICTIONS_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    / "traffic_speed_test_predictions.csv"
)
METRICS_FILE = ROOT / "backend/models/traffic_speed_metrics.json"

OUTPUT_DIR = ROOT / "backend/evaluation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("\n========== TRAFFIC MODEL EVALUATION ==========")

# Load saved model and test predictions
artifact = joblib.load(MODEL_FILE)
model = artifact["model"]

predictions = pd.read_csv(PREDICTIONS_FILE)
with open(METRICS_FILE, "r", encoding="utf-8") as file:
    original_metrics = json.load(file)

# ------------------------------------------------
# 1. AREA-WISE PERFORMANCE
# ------------------------------------------------

def calculate_metrics(group):
    actual = group["actual_next_speed_kmh"]
    predicted = group["predicted_next_speed_kmh"]

    return pd.Series({
        "records": len(group),
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "R2": r2_score(actual, predicted) if len(group) > 1 else np.nan
    })

area_metrics = (
    predictions.groupby("area_name")
    .apply(calculate_metrics, include_groups=False)
    .round(4)
)

print("\n========== AREA-WISE MODEL PERFORMANCE ==========")
print(area_metrics.to_string())

area_metrics.to_csv(OUTPUT_DIR / "traffic_speed_area_metrics.csv")

# ------------------------------------------------
# 2. ERROR ANALYSIS
# ------------------------------------------------

predictions["absolute_error"] = abs(
    predictions["actual_next_speed_kmh"]
    - predictions["predicted_next_speed_kmh"]
)

predictions["percentage_error"] = (
    predictions["absolute_error"]
    / predictions["actual_next_speed_kmh"].clip(lower=0.1)
) * 100

print("\n========== ERROR ANALYSIS ==========")
print("Mean absolute error:",
      round(predictions["absolute_error"].mean(), 4), "km/h")

print("Median absolute error:",
      round(predictions["absolute_error"].median(), 4), "km/h")

print("Errors within 5 km/h:",
      round((predictions["absolute_error"] <= 5).mean() * 100, 2), "%")

print("Errors within 10 km/h:",
      round((predictions["absolute_error"] <= 10).mean() * 100, 2), "%")

# ------------------------------------------------
# 3. FEATURE IMPORTANCE
# ------------------------------------------------

preprocessor = model.named_steps["preprocessor"]
regressor = model.named_steps["regressor"]

feature_names = preprocessor.get_feature_names_out()
importance_values = regressor.feature_importances_

importance = pd.DataFrame({
    "feature": feature_names,
    "importance": importance_values
}).sort_values("importance", ascending=False)

print("\n========== TOP 15 FEATURE IMPORTANCES ==========")
print(importance.head(15).round(5).to_string(index=False))

importance.to_csv(
    OUTPUT_DIR / "traffic_speed_feature_importance.csv",
    index=False
)

# ------------------------------------------------
# 4. BASELINE COMPARISON
# ------------------------------------------------

baseline_mae = mean_absolute_error(
    predictions["actual_next_speed_kmh"],
    predictions["persistence_baseline_kmh"]
)

model_mae = mean_absolute_error(
    predictions["actual_next_speed_kmh"],
    predictions["predicted_next_speed_kmh"]
)

improvement = (
    (baseline_mae - model_mae) / baseline_mae
) * 100

print("\n========== BASELINE COMPARISON ==========")
print("Random Forest MAE:", round(model_mae, 4))
print("Persistence MAE:", round(baseline_mae, 4))
print("MAE improvement:", round(improvement, 2), "%")

# ------------------------------------------------
# 5. SAVE EVALUATION SUMMARY
# ------------------------------------------------

summary = {
    "overall_random_forest": original_metrics["random_forest"],
    "overall_persistence_baseline": original_metrics["persistence_baseline"],
    "area_wise_metrics": area_metrics.reset_index().to_dict("records"),
    "mean_absolute_error": round(float(model_mae), 4),
    "median_absolute_error": round(
        float(predictions["absolute_error"].median()), 4
    ),
    "within_5_kmh_percentage": round(
        float((predictions["absolute_error"] <= 5).mean() * 100), 2
    ),
    "within_10_kmh_percentage": round(
        float((predictions["absolute_error"] <= 10).mean() * 100), 2
    ),
    "baseline_mae_improvement_percentage": round(float(improvement), 2)
}

with open(
    OUTPUT_DIR / "traffic_speed_evaluation_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)

print("\n========== EVALUATION FILES SAVED ==========")
print("backend/evaluation/traffic_speed_area_metrics.csv")
print("backend/evaluation/traffic_speed_feature_importance.csv")
print("backend/evaluation/traffic_speed_evaluation_summary.json")

print("\nMODEL EVALUATION COMPLETED")
