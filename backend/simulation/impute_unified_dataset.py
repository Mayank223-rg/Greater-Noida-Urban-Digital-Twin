
import pandas as pd
import numpy as np
from pathlib import Path

INPUT_FILE = Path(
    "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004.csv"
)

OUTPUT_FILE = Path(
    "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004_imputed.csv"
)

df = pd.read_csv(INPUT_FILE, low_memory=False)

original_rows = len(df)

traffic_cols = [
     "speed", "speed_kmh", "density", "occupancy",
    "flow", "waitingTime", "timeLoss", "traveltime"
]

pollution_cols = ["co", "no2", "o3", "pm10", "pm25", "so2"]

print("\n========== STARTING DATA IMPUTATION ==========")

# --------------------------------------------------
# 1. TRAFFIC: Encode inactive road-hour measurements
# --------------------------------------------------

print("\n1. Processing traffic measurements...")

inactive = df["traffic_active"].eq(0)

for col in traffic_cols:
    if col in df.columns:
        df.loc[inactive, col] = 0

# Active records have only 42 missing travel-time values.
# First use the median for the same road, based on its
# other active observations. Then use the area median.

if "traveltime" in df.columns:
    active_missing = (
        df["traffic_active"].eq(1) & df["traveltime"].isna()
    )

    road_medians = (
        df.loc[df["traffic_active"].eq(1)]
        .groupby("id")["traveltime"]
        .median()
    )

    missing_indices = df.index[active_missing]

    df.loc[missing_indices, "traveltime"] = (
        df.loc[missing_indices, "id"].map(road_medians)
    )

    # Fallback for roads without another valid travel-time value.
    area_medians = (
        df.loc[df["traffic_active"].eq(1)]
        .groupby("area_name")["traveltime"]
        .median()
    )

    still_missing = (
        df["traffic_active"].eq(1) & df["traveltime"].isna()
    )

    df.loc[still_missing, "traveltime"] = (
        df.loc[still_missing, "area_name"].map(area_medians)
    )

# --------------------------------------------------
# 2. POLLUTION: Interpolate short internal gaps
# --------------------------------------------------

print("\n2. Processing pollution measurements...")

# One pollution value per area and hour is sufficient.
# The unified dataset repeats area-level values across roads.

hourly = (
    df.groupby(["area_name", "hour"], as_index=False)[pollution_cols]
    .first()
)

hourly = hourly.sort_values(["area_name", "hour"]).copy()

# Record which values are genuinely observed before imputation.
for col in pollution_cols:
    hourly[col + "_was_imputed"] = False

for area in hourly["area_name"].unique():

    area_mask = hourly["area_name"].eq(area)
    area_data = hourly.loc[area_mask].sort_values("hour")

    for col in pollution_cols:

        original_missing = area_data[col].isna()

        # Fill only internal gaps, with a maximum of two
        # consecutive missing hourly values.
        interpolated = area_data[col].interpolate(
            method="linear",
            limit=2,
            limit_area="inside"
        )

        filled = original_missing & interpolated.notna()

        hourly.loc[area_data.index, col] = interpolated.values
        hourly.loc[area_data.index, col + "_was_imputed"] = (
            filled.values
        )

# Map area-hour pollution values back to every road record.
hourly_indexed = hourly.set_index(["area_name", "hour"])

for col in pollution_cols:
    value_map = hourly_indexed[col]
    imputed_map = hourly_indexed[col + "_was_imputed"]

    row_keys = pd.MultiIndex.from_arrays(
        [df["area_name"], df["hour"]]
    )

    df[col] = value_map.reindex(row_keys).to_numpy()
    df[col + "_was_imputed"] = (
        imputed_map.reindex(row_keys)
        .fillna(False)
        .to_numpy(dtype=bool)
    )

# --------------------------------------------------
# 3. AVAILABILITY FLAGS
# --------------------------------------------------

print("\n3. Processing availability flags...")

availability_cols = [
    col for col in df.columns
    if col.endswith("_available")
]

for col in availability_cols:
    normalized = (
        df[col]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    df[col] = (
        normalized
        .map({"true": True, "false": False})
        .astype("boolean")
        .fillna(False)
        .astype(bool)
    )
# --------------------------------------------------
# 4. REMOVE FEATURES WITH 100% MISSING VALUES
# --------------------------------------------------

print("\n4. Removing unusable columns...")

drop_cols = [
    col for col in [
        "jamLengthInMeters",
        "maxJamLengthInMeters"
    ]
    if col in df.columns
]

df.drop(columns=drop_cols, inplace=True)

# --------------------------------------------------
# 5. SAVE SEPARATE PROCESSED DATASET
# --------------------------------------------------

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(OUTPUT_FILE, index=False)

# --------------------------------------------------
# 6. VALIDATION REPORT
# --------------------------------------------------

print("\n========== IMPUTATION SUMMARY ==========")

print("Original rows:", original_rows)
print("Processed rows:", len(df))
print("Processed columns:", len(df.columns))

print("\nTraffic activity:")
print(df["traffic_active"].value_counts().to_string())

print("\nRemaining missing values:")
remaining = df.isna().sum()
remaining = remaining[remaining > 0]

if remaining.empty:
    print("No missing values remain.")
else:
    print(remaining.to_string())

print("\nImputed pollution values:")

for col in pollution_cols:
    flag = col + "_was_imputed"
    print(f"{col}: {int(df[flag].sum())}")

print("\nPollution values still unavailable by area:")

for area, group in df.groupby("area_name"):
    print(f"\n{area}")

    for col in pollution_cols:
        print(f"{col}: {int(group[col].isna().sum())}")

print("\nRemoved columns:", drop_cols)
print("\nOutput saved to:", OUTPUT_FILE)
print("\n========== IMPUTATION COMPLETED ==========")
