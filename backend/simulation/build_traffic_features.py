
import pandas as pd
from pathlib import Path

# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_study_area_traffic.csv"
)

CLEAN_ROADS_FILE = (
    ROOT / "backend/data/processed/"
    "study_area_roads_clean.csv"
)

OUTPUT_DIR = (
    ROOT / "backend/data/processed/traffic_features"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = (
    OUTPUT_DIR / "greater_noida_traffic_ml_clean.csv"
)


# -----------------------------------------
# LOAD CLEAN ROAD REFERENCE
# -----------------------------------------

print("\nBUILDING CLEAN TRAFFIC ML DATASET")
print("---------------------------------")

roads = pd.read_csv(
    CLEAN_ROADS_FILE,
    dtype={"road_edge_id": str}
)

clean_road_ids = set(
    roads["road_edge_id"].astype(str)
)

print("Clean road reference:", len(clean_road_ids))


# -----------------------------------------
# LOAD TRAFFIC DATA
# -----------------------------------------

df = pd.read_csv(
    INPUT_FILE,
    dtype={"id": str}
)

print("Original traffic records:", len(df))


# -----------------------------------------
# FILTER RAILWAY / NON-STUDY EDGES
# -----------------------------------------

df["id"] = df["id"].astype(str)

df = df[
    df["id"].isin(clean_road_ids)
].copy()

print("Records after clean-road filtering:", len(df))

matched_ids = set(df["id"].unique())

if matched_ids != clean_road_ids:
    raise ValueError(
        "Road matching failed. "
        "Some clean road IDs are missing from traffic data."
    )


# -----------------------------------------
# NUMERIC CONVERSION
# -----------------------------------------

numeric_columns = [
    "interval_begin",
    "interval_end",
    "sampledSeconds",
    "density",
    "laneDensity",
    "occupancy",
    "waitingTime",
    "timeLoss",
    "speed",
    "flow",
    "departed",
    "arrived",
    "entered",
    "left",
    "traveltime",
    "jamLengthInMeters",
    "maxJamLengthInMeters"
]

for column in numeric_columns:

    if column in df.columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )


# -----------------------------------------
# SIMULATION ACTIVITY INDICATOR
# -----------------------------------------

df["simulation_active"] = (
    df["sampledSeconds"] > 0
).astype(int)

df["data_source"] = "SUMO_SIMULATION"


# -----------------------------------------
# TIME FEATURES
# -----------------------------------------

df["timestamp_seconds"] = df["interval_begin"]

df["hour"] = (
    df["interval_begin"] // 3600
).astype("Int64")

df["minute"] = (
    (df["interval_begin"] % 3600) // 60
).astype("Int64")

df["day_segment"] = pd.cut(
    df["hour"],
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
# SPEED CONVERSION
# -----------------------------------------

# SUMO speed is measured in metres per second.

df["speed_kmh"] = df["speed"] * 3.6


# -----------------------------------------
# SELECT ML FEATURES
# -----------------------------------------

selected_columns = [
    "interval_begin",
    "interval_end",
    "timestamp_seconds",
    "hour",
    "minute",
    "day_segment",

    "id",
    "area_id",
    "area_name",

    "road_length_m",
    "speed_limit_mps",
    "lane_count",
    "distance_from_area_m",

    "simulation_active",
    "data_source",
    "sampledSeconds",

    "speed",
    "speed_kmh",
    "density",
    "laneDensity",
    "occupancy",

    "flow",
    "entered",
    "left",
    "departed",
    "arrived",

    "waitingTime",
    "timeLoss",
    "traveltime",

    "jamLengthInMeters",
    "maxJamLengthInMeters"
]

selected_columns = [
    column for column in selected_columns
    if column in df.columns
]

ml_df = df[selected_columns].copy()


# -----------------------------------------
# SORT DATA
# -----------------------------------------

ml_df.sort_values(
    ["area_name", "id", "interval_begin"],
    inplace=True
)

ml_df.reset_index(drop=True, inplace=True)


# -----------------------------------------
# SAVE CLEAN DATASET
# -----------------------------------------

ml_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# -----------------------------------------
# FINAL SUMMARY
# -----------------------------------------

print("\nCLEAN TRAFFIC ML DATASET SUMMARY")
print("--------------------------------")

print("Total records:", len(ml_df))
print("Total features:", len(ml_df.columns))
print("Unique road segments:", ml_df["id"].nunique())

print("\nRecords by study area:")

print(
    ml_df.groupby("area_name").size().to_string()
)

print("\nSimulation activity distribution:")

print(
    ml_df["simulation_active"]
    .value_counts()
    .rename(index={
        0: "No simulated traffic",
        1: "Simulated traffic present"
    })
    .to_string()
)

print("\nMissing values in important features:")

for column in [
    "speed",
    "density",
    "occupancy",
    "flow",
    "waitingTime"
]:

    if column in ml_df.columns:

        print(
            column,
            ":",
            ml_df[column].isna().sum()
        )

print("\nData source:", ml_df["data_source"].iloc[0])

print("\nSaved:", OUTPUT_FILE)

print("\nCLEAN TRAFFIC ML DATASET CREATED")
