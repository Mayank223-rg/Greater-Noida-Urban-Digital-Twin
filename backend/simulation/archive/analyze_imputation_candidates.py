
import pandas as pd

FILE = (
    "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004.csv"
)

df = pd.read_csv(FILE, low_memory=False)

traffic_cols = [
    "speed", "speed_kmh", "density", "occupancy",
    "flow", "waitingTime", "timeLoss", "traveltime"
]

pollution_cols = ["co", "no2", "o3", "pm10", "pm25", "so2"]

print("\n========== 1. TRAFFIC MISSINGNESS ==========")

for col in traffic_cols:
    if col not in df.columns:
        continue

    print(f"\n{col}")
    print(
        df.groupby("traffic_active", dropna=False)[col]
        .agg(
            total="size",
            missing=lambda x: x.isna().sum()
        )
        .to_string()
    )

print("\n========== 2. POLLUTION COVERAGE BY AREA ==========")

for area, group in df.groupby("area_name"):
    print(f"\n{area}: {len(group)} rows")

    print(
        "Sensor coverage:",
        int(group["pollution_sensor_coverage"].sum())
    )

    print(
        "Pollution available:",
        int(group["pollution_data_available"].sum())
    )

    for col in pollution_cols:
        if col in group.columns:
            print(
                f"{col}: "
                f"{group[col].notna().sum()} available, "
                f"{group[col].isna().sum()} missing"
            )

print("\n========== 3. POLLUTION HOURLY GAPS ==========")

# Pollution is area-level data repeated across roads.
# Reduce it to one record per area and hour before checking gaps.

pollution_hourly = (
    df.groupby(["area_name", "hour"], as_index=False)[pollution_cols]
    .first()
)

for area, group in pollution_hourly.groupby("area_name"):
    group = group.sort_values("hour")

    print(f"\n{area}")

    for col in pollution_cols:
        missing_hours = group.loc[
            group[col].isna(), "hour"
        ].tolist()

        available_hours = group.loc[
            group[col].notna(), "hour"
        ].tolist()

        print(f"{col}:")
        print("  Available hours:", available_hours)
        print("  Missing hours:", missing_hours)

print("\n========== 4. JAM-LENGTH COLUMNS ==========")

for col in ["jamLengthInMeters", "maxJamLengthInMeters"]:
    if col in df.columns:
        print(
            f"{col}: {df[col].notna().sum()} non-missing values"
        )

print("\n========== ANALYSIS COMPLETED ==========")
