
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_traffic_ml_clean.csv"
)

ROADS_FILE = (
    ROOT / "backend/data/processed/"
    "study_area_roads_clean.csv"
)

print("\nCLEAN TRAFFIC ML DATASET VALIDATION")
print("-----------------------------------")

df = pd.read_csv(FILE)
roads = pd.read_csv(ROADS_FILE, dtype={"road_edge_id": str})

# Basic dataset checks
print("\nBASIC INFORMATION")
print("Total records:", len(df))
print("Total features:", len(df.columns))
print("Unique road segments:", df["id"].nunique())
print("Unique time intervals:", df["interval_begin"].nunique())

# Road coverage
expected_roads = set(roads["road_edge_id"].astype(str))
actual_roads = set(df["id"].astype(str))

print("\nROAD COVERAGE")
print("Expected roads:", len(expected_roads))
print("Present roads:", len(actual_roads))
print("Missing roads:", len(expected_roads - actual_roads))

# Interval coverage
print("\nINTERVAL COVERAGE")
interval_counts = df.groupby("id")["interval_begin"].nunique()

print("Expected intervals per road: 288")
print("Minimum intervals:", interval_counts.min())
print("Maximum intervals:", interval_counts.max())
print("Roads with incomplete intervals:", (interval_counts != 288).sum())

# Duplicate checks
duplicates = df.duplicated(
    subset=["id", "interval_begin"]
).sum()

print("\nDUPLICATE CHECK")
print("Duplicate road/time records:", duplicates)

# Active traffic checks
active = df[df["simulation_active"] == 1]
inactive = df[df["simulation_active"] == 0]

print("\nTRAFFIC ACTIVITY")
print("Active records:", len(active))
print("Inactive records:", len(inactive))

print("\nACTIVE RECORD MISSING VALUES")
for column in ["speed", "density", "occupancy", "flow", "waitingTime"]:
    print(column, ":", active[column].isna().sum())

print("\nINACTIVE RECORD MISSING VALUES")
for column in ["speed", "density", "occupancy", "flow", "waitingTime"]:
    print(column, ":", inactive[column].isna().sum())

# Speed validation
print("\nACTIVE SPEED SUMMARY (km/h)")
print(active["speed_kmh"].describe().round(2))

print("\nSOURCE VALIDATION")
print(df["data_source"].value_counts().to_string())

# Final status
checks = {
    "All roads present": actual_roads == expected_roads,
    "288 intervals per road": (interval_counts == 288).all(),
    "No duplicate records": duplicates == 0,
    "No missing active speeds": active["speed"].notna().all(),
    "No missing active flows": active["flow"].notna().all(),
}

print("\nFINAL VALIDATION CHECKS")
for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

print("\nOVERALL STATUS:",
      "PASS" if all(checks.values()) else "REQUIRES INVESTIGATION")

print("\nVALIDATION COMPLETED")
