
import pandas as pd
from pathlib import Path

# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

ROOT = Path(__file__).resolve().parents[3]

INPUT_FILE = (
    ROOT /
    "backend/data/raw/real/pollution/"
    "greater_noida_pollution_20221004.csv"
)

REFERENCE_DATE = "2022-10-04"

EXPECTED_SENSORS = {
    20209, 20191, 20177, 20180, 20181, 20227,
    20242, 20241, 20232, 20237, 20230, 20244
}

# -----------------------------------------
# LOAD DATA
# -----------------------------------------

print("\nPOLLUTION DATASET VALIDATION")
print("=" * 60)

if not INPUT_FILE.exists():
    raise SystemExit(f"Input file not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE)

print("Input file:", INPUT_FILE)
print("Total records:", len(df))
print("Total columns:", len(df.columns))

# -----------------------------------------
# CONVERT TIMESTAMPS
# -----------------------------------------

df["timestamp_start_local"] = pd.to_datetime(
    df["timestamp_start_local"],
    errors="coerce"
)

df["timestamp_end_local"] = pd.to_datetime(
    df["timestamp_end_local"],
    errors="coerce"
)

df["timestamp_start_utc"] = pd.to_datetime(
    df["timestamp_start_utc"],
    utc=True,
    errors="coerce"
)

df["timestamp_end_utc"] = pd.to_datetime(
    df["timestamp_end_utc"],
    utc=True,
    errors="coerce"
)

# -----------------------------------------
# BASIC STRUCTURAL CHECKS
# -----------------------------------------

print("\n1. STRUCTURAL CHECK")
print("-" * 60)

print("Unique stations:", df["area_name"].nunique())
print("Unique pollutants:", df["parameter"].nunique())
print("Unique sensors:", df["sensor_id"].nunique())

print(
    "Expected sensors:",
    len(EXPECTED_SENSORS)
)

print(
    "Actual sensor IDs:",
    sorted(df["sensor_id"].dropna().unique())
)

missing_sensors = (
    EXPECTED_SENSORS -
    set(df["sensor_id"].dropna().astype(int))
)

print("Missing sensor IDs:", sorted(missing_sensors))

# -----------------------------------------
# MISSING VALUE CHECK
# -----------------------------------------

print("\n2. MISSING VALUE CHECK")
print("-" * 60)

print(df.isnull().sum().to_string())

# -----------------------------------------
# DUPLICATE CHECK
# -----------------------------------------

print("\n3. DUPLICATE CHECK")
print("-" * 60)

duplicate_starts = df.duplicated(
    subset=["sensor_id", "timestamp_start_utc"]
).sum()

duplicate_intervals = df.duplicated(
    subset=[
        "sensor_id",
        "timestamp_start_utc",
        "timestamp_end_utc"
    ]
).sum()

print("Duplicate sensor start timestamps:", duplicate_starts)
print("Duplicate complete intervals:", duplicate_intervals)

# -----------------------------------------
# DATE RANGE CHECK
# -----------------------------------------

print("\n4. DATE RANGE CHECK")
print("-" * 60)

print(
    "Earliest local timestamp:",
    df["timestamp_start_local"].min()
)

print(
    "Latest local timestamp:",
    df["timestamp_start_local"].max()
)

print("Reference date:", REFERENCE_DATE)

# -----------------------------------------
# RECORD COUNTS PER SENSOR
# -----------------------------------------

print("\n5. SENSOR-WISE RECORD COUNTS")
print("-" * 60)

sensor_counts = (
    df.groupby(["area_name", "parameter", "sensor_id"])
    .size()
    .reset_index(name="records")
)

print(sensor_counts.to_string(index=False))

# -----------------------------------------
# PERIOD DURATION ANALYSIS
# -----------------------------------------

print("\n6. MEASUREMENT INTERVAL ANALYSIS")
print("-" * 60)

df["duration_minutes"] = (
    df["timestamp_end_utc"] -
    df["timestamp_start_utc"]
).dt.total_seconds() / 60

print(
    df.groupby("sensor_id")["duration_minutes"]
    .agg(["min", "max", "mean"])
    .to_string()
)

# -----------------------------------------
# OVERLAPPING INTERVAL CHECK
# -----------------------------------------

print("\n7. OVERLAPPING INTERVAL CHECK")
print("-" * 60)

overlap_results = []

for sensor_id, group in df.groupby("sensor_id"):

    group = group.sort_values("timestamp_start_utc")

    previous_end = group["timestamp_end_utc"].shift(1)

    overlaps = (
        group["timestamp_start_utc"] < previous_end
    ).sum()

    overlap_results.append({
        "sensor_id": sensor_id,
        "overlapping_intervals": int(overlaps)
    })

overlap_df = pd.DataFrame(overlap_results)

print(overlap_df.to_string(index=False))

print(
    "Total overlapping intervals:",
    overlap_df["overlapping_intervals"].sum()
)

# -----------------------------------------
# VALUE AND UNIT CHECK
# -----------------------------------------

print("\n8. MEASUREMENT VALUE CHECK")
print("-" * 60)

df["value"] = pd.to_numeric(
    df["value"],
    errors="coerce"
)

print("Missing numeric values:", df["value"].isna().sum())
print("Negative values:", (df["value"] < 0).sum())

print(
    df.groupby(["parameter", "unit"])["value"]
    .agg(["count", "min", "max", "mean"])
    .to_string()
)

# -----------------------------------------
# FINAL STATUS
# -----------------------------------------

print("\n9. VALIDATION SUMMARY")
print("-" * 60)

print("Total records:", len(df))
print("All expected sensors present:", len(missing_sensors) == 0)
print("Missing values:", int(df.isnull().sum().sum()))
print("Duplicate start timestamps:", duplicate_starts)
print("Overlapping intervals:", int(overlap_df["overlapping_intervals"].sum()))

print("\nPOLLUTION DATASET VALIDATION COMPLETED")
