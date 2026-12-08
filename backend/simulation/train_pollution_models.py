import os
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

SOURCE = r"backend\data\processed\pollution\greater_noida_pollution_hourly_clean.csv"
OUTPUT = r"backend\data\processed\pollution\model_outputs"

os.makedirs(OUTPUT, exist_ok=True)

df = pd.read_csv(SOURCE)
df["period_start"] = pd.to_datetime(df["period_start"])
df = df.sort_values(["station_id", "period_start"]).reset_index(drop=True)

features = [
    "AT", "RH", "WS", "Benzene", "CO", "NH3",
    "NO", "NO2", "NOx", "Ozone", "SO2",
    "Toluene", "WD", "PM2.5", "PM10"
]

hour = df["period_start"].dt.hour
day = df["period_start"].dt.dayofweek

df["hour_sin"] = np.sin(2 * np.pi * hour / 24)
df["hour_cos"] = np.cos(2 * np.pi * hour / 24)
df["day_sin"] = np.sin(2 * np.pi * day / 7)
df["day_cos"] = np.cos(2 * np.pi * day / 7)

features += ["hour_sin", "hour_cos", "day_sin", "day_cos"]

station_encoded = pd.get_dummies(
    df["station_id"], prefix="station", dtype=int
)
X = pd.concat([df[features], station_encoded], axis=1)

all_predictions = []
metrics = {}

for target in ["PM2.5", "PM10"]:

    target_name = target.replace(".", "")

    work = df[["station_id", "period_start", target]].copy()
    work["actual_next"] = work.groupby("station_id")[target].shift(-1)
    work["target_time"] = work.groupby("station_id")["period_start"].shift(-1)

    valid = work["actual_next"].notna()

    train_indices = []
    test_indices = []

    for station, group in work.loc[valid].groupby("station_id", sort=False):
        indices = group.index.tolist()
        cutoff = int(len(indices) * 0.80)
        train_indices.extend(indices[:cutoff])
        test_indices.extend(indices[cutoff:])

    X_train = X.loc[train_indices]
    y_train = work.loc[train_indices, "actual_next"].astype(float)

    # Common test rows: actual target and persistence input both available
    test_data = work.loc[test_indices].copy()
    test_data = test_data[
        test_data["actual_next"].notna() &
        test_data[target].notna()
    ]

    X_test = X.loc[test_data.index]
    y_test = test_data["actual_next"].astype(float)

    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("random_forest", RandomForestRegressor(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        ))
    ])

    model.fit(X_train, y_train)
    predicted = model.predict(X_test)

    baseline = test_data[target].astype(float).values

    results = {
        "training_rows": len(X_train),
        "testing_rows": len(X_test),
        "random_forest": {
            "MAE": float(mean_absolute_error(y_test, predicted)),
            "RMSE": float(np.sqrt(mean_squared_error(y_test, predicted))),
            "R2": float(r2_score(y_test, predicted))
        },
        "persistence_baseline": {
            "MAE": float(mean_absolute_error(y_test, baseline)),
            "RMSE": float(np.sqrt(mean_squared_error(y_test, baseline))),
            "R2": float(r2_score(y_test, baseline))
        }
    }

    metrics[target] = results

    prediction = test_data[
        ["station_id", "period_start", "target_time"]
    ].copy()

    prediction["target"] = target
    prediction["actual"] = y_test.values
    prediction["random_forest_prediction"] = predicted
    prediction["persistence_prediction"] = baseline

    all_predictions.append(prediction)

    joblib.dump({
        "pipeline": model,
        "features": list(X.columns),
        "target": target,
        "stations": sorted(df["station_id"].unique())
    }, os.path.join(OUTPUT, f"{target_name}_random_forest.joblib"))

    print(f"\n{'=' * 45}")
    print(f"{target} NEXT-HOUR PREDICTION")
    print(f"{'=' * 45}")
    print("Training rows:", len(X_train))
    print("Testing rows:", len(X_test))

    for name, scores in results.items():
        print(f"\n{name.upper()}")
        if isinstance(scores, dict):
            for metric, value in scores.items():
                print(f"{metric}: {value:.4f}")
        else:
            print(f"{name}: {scores}")

predictions = pd.concat(all_predictions, ignore_index=True)

predictions.to_csv(
    os.path.join(OUTPUT, "pollution_predictions.csv"),
    index=False
)

with open(
    os.path.join(OUTPUT, "pollution_model_metrics.json"), "w"
) as f:
    json.dump(metrics, f, indent=4)

print("\nTRAINING COMPLETED SUCCESSFULLY")
print("Output folder:", OUTPUT)
print("Files generated:")
print("- PM25_random_forest.joblib")
print("- PM10_random_forest.joblib")
print("- pollution_predictions.csv")
print("- pollution_model_metrics.json")

