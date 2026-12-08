
import pandas as pd
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "backend/data/processed/traffic_features/"
    / "greater_noida_hourly_traffic_ml.csv"
)

print("\nHOURLY TRAFFIC DATASET VALIDATION")
print("---------------------------------")

df = pd.read_csv(FILE)

print("\nBASIC INFORMATION")
print("Total records:", len(df))
print("Total columns:", len(df.columns))
print("Unique roads:", df["id"].nunique())
print("Unique hours:", df["hour"].nunique())
print("Study areas:", df["area_name"].nunique())

print("\nROAD COVERAGE")

road_hours = df.groupby("id")["hour"].nunique()

print("Minimum hours per road:", road_hours.min())
print("Maximum hours per road:", road_hours.max())

print(
    "Roads with incomplete hours:",
    (road_hours != 24).sum()
)

print("\nDUPLICATE CHECK")

duplicates = df.duplicated(
    subset=["id", "hour"]
).sum()

print("Duplicate road-hour records:", duplicates)

print("\nTRAFFIC ACTIVITY")

print(
    df["traffic_active"]
    .value_counts()
    .to_string()
)

print("\nACTIVE RECORD CHECK")

active = df[df["traffic_active"] == 1]

for col in [
    "speed",
    "density",
    "occupancy",
    "flow",
    "waitingTime"
]:
    print(
        col,
        "missing:",
        active[col].isna().sum()
    )

print("\nAREA-WISE HOURLY RECORDS")

print(
    df.groupby("area_name").size().to_string()
)

print("\nFINAL VALIDATION")

checks = {
    "Expected record count": len(df) == 4024 * 24,
    "All 24 hours present": df["hour"].nunique() == 24,
    "All roads have 24 hours": (road_hours == 24).all(),
    "No duplicate road-hour records": duplicates == 0,
    "No missing active speeds": active["speed"].notna().all(),
    "No missing active flows": active["flow"].notna().all()
}

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

print(
    "\nOVERALL STATUS:",
    "PASS" if all(checks.values()) else "CHECK REQUIRED"
)

print("\nVALIDATION COMPLETED")
