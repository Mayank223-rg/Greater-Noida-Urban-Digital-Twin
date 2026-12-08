
import pandas as pd
from pathlib import Path


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/traffic_features/"
    / "greater_noida_traffic_ml_clean.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend/data/processed/traffic_features"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = (
    OUTPUT_DIR / "greater_noida_hourly_traffic_ml.csv"
)


# -----------------------------------------
# LOAD FIVE-MINUTE DATA
# -----------------------------------------

print("\nBUILDING HOURLY TRAFFIC DATASET")
print("--------------------------------")

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        f"Input dataset not found: {INPUT_FILE}"
    )

df = pd.read_csv(INPUT_FILE)

print("Input records:", len(df))


# -----------------------------------------
# CHECK REQUIRED COLUMNS
# -----------------------------------------

required_columns = [
    "interval_begin",
    "id",
    "area_name",
    "sampledSeconds",
    "speed",
    "density",
    "occupancy",
    "flow",
    "waitingTime"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# -----------------------------------------
# NUMERIC CONVERSION
# -----------------------------------------

numeric_columns = [
    "interval_begin",
    "sampledSeconds",
    "speed",
    "density",
    "occupancy",
    "flow",
    "waitingTime",
    "timeLoss",
    "traveltime",
    "entered",
    "left",
    "departed",
    "arrived",
    "jamLengthInMeters",
    "maxJamLengthInMeters",
    "road_length_m",
    "speed_limit_mps",
    "lane_count",
    "distance_from_area_m"
]

for col in numeric_columns:

    if col in df.columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )


# -----------------------------------------
# CREATE TIME FEATURES
# -----------------------------------------

df["hour"] = (
    df["interval_begin"] // 3600
).astype(int)

df["hour"] = df["hour"].clip(0, 23)

df["timestamp_seconds"] = df["hour"] * 3600


# -----------------------------------------
# IDENTIFY ACTIVE TRAFFIC
# -----------------------------------------

df["active_interval"] = (
    df["sampledSeconds"].fillna(0) > 0
).astype(int)

active_count = int(df["active_interval"].sum())

print("Active five-minute records:", active_count)


# -----------------------------------------
# DEFINE GROUPING COLUMNS
# -----------------------------------------

group_columns = [
    "id",
    "area_name",
    "hour"
]

if "area_id" in df.columns:
    group_columns.insert(1, "area_id")


# -----------------------------------------
# AGGREGATE NUMERIC FEATURES
# -----------------------------------------

mean_columns = [
    "speed",
    "density",
    "occupancy",
    "flow",
    "waitingTime",
    "timeLoss",
    "traveltime",
    "jamLengthInMeters",
    "maxJamLengthInMeters"
]

sum_columns = [
    "entered",
    "left",
    "departed",
    "arrived"
]

metadata_columns = [
    "road_length_m",
    "speed_limit_mps",
    "lane_count",
    "distance_from_area_m"
]

aggregation = {}

for col in mean_columns:
    if col in df.columns:
        aggregation[col] = "mean"

for col in sum_columns:
    if col in df.columns:
        aggregation[col] = "sum"

for col in metadata_columns:
    if col in df.columns:
        aggregation[col] = "first"

aggregation["active_interval"] = "sum"
aggregation["sampledSeconds"] = "sum"


# -----------------------------------------
# BUILD HOURLY DATASET
# -----------------------------------------

hourly = (
    df.groupby(group_columns, observed=True)
    .agg(aggregation)
    .reset_index()
)

hourly.rename(
    columns={
        "active_interval": "active_intervals",
        "sampledSeconds": "total_sampled_seconds"
    },
    inplace=True
)


# -----------------------------------------
# CALCULATE ACTIVITY FEATURES
# -----------------------------------------

EXPECTED_INTERVALS = 12

hourly["expected_intervals"] = EXPECTED_INTERVALS

hourly["inactive_intervals"] = (
    EXPECTED_INTERVALS
    - hourly["active_intervals"]
)

hourly["activity_percentage"] = (
    hourly["active_intervals"]
    / EXPECTED_INTERVALS
) * 100

hourly["traffic_active"] = (
    hourly["active_intervals"] > 0
).astype(int)

hourly["timestamp_seconds"] = (
    hourly["hour"] * 3600
)


# -----------------------------------------
# CONVERT SPEED TO KM/H
# -----------------------------------------

hourly["speed_kmh"] = (
    hourly["speed"] * 3.6
)


# -----------------------------------------
# ADD DAY SEGMENT
# -----------------------------------------

hourly["day_segment"] = pd.cut(
    hourly["hour"],
    bins=[-1, 5, 10, 16, 20, 23],
    labels=[
        "Night",
        "Morning",
        "Afternoon",
        "Evening",
        "Late_Night"
    ]
)


# -----------------------------------------
# SORT DATA
# -----------------------------------------

hourly.sort_values(
    ["area_name", "id", "hour"],
    inplace=True
)

hourly.reset_index(drop=True, inplace=True)


# -----------------------------------------
# SAVE DATASET
# -----------------------------------------

hourly.to_csv(
    OUTPUT_FILE,
    index=False
)


# -----------------------------------------
# DISPLAY SUMMARY
# -----------------------------------------

print("\nHOURLY TRAFFIC DATASET SUMMARY")
print("--------------------------------")

print("Total hourly records:", len(hourly))

print(
    "Unique road segments:",
    hourly["id"].nunique()
)

print(
    "Unique hours:",
    hourly["hour"].nunique()
)

print(
    "Study areas:",
    hourly["area_name"].nunique()
)

print("\nRecords by study area:")

print(
    hourly.groupby("area_name").size().to_string()
)

print("\nTraffic activity distribution:")

print(
    hourly["traffic_active"]
    .value_counts()
    .rename({
        0: "No simulated traffic",
        1: "Simulated traffic present"
    })
    .to_string()
)

print("\nAverage hourly activity percentage:")

print(
    hourly.groupby("area_name")[
        "activity_percentage"
    ].mean().round(2).to_string()
)

print("\nMissing values in traffic measurements:")

for col in [
    "speed",
    "density",
    "occupancy",
    "flow",
    "waitingTime"
]:

    if col in hourly.columns:
        print(
            col,
            ":",
            hourly[col].isna().sum()
        )

print("\nSaved:", OUTPUT_FILE)

print("\nHOURLY TRAFFIC DATASET CREATED SUCCESSFULLY")
