import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend/data/processed/pollution_features/"
    "greater_noida_pollution_hourly_20221004.csv"
)

df = pd.read_csv(FILE)

df["timestamp_start_local"] = pd.to_datetime(
    df["timestamp_start_local"]
)
df["timestamp_end_local"] = pd.to_datetime(
    df["timestamp_end_local"]
)

print("\nHOURLY POLLUTION DATASET VALIDATION")
print("=" * 65)

print("Total records:", len(df))
print("Total columns:", len(df.columns))
print("Unique sensors:", df["sensor_id"].nunique())
print("Unique pollutants:", df["parameter"].nunique())
print("Study areas:", df["area_name"].nunique())

print("\nSENSOR COVERAGE")
print("-" * 65)

sensor_counts = df.groupby(
    ["area_name", "parameter", "sensor_id"]
).size()

print(sensor_counts.to_string())

print("\nMISSING VALUES")
print("-" * 65)
print(df.isnull().sum().to_string())

print("\nDUPLICATE CHECK")
print("-" * 65)

duplicates = df.duplicated(
    subset=["sensor_id", "timestamp_start_local"]
).sum()

print("Duplicate sensor-start records:", duplicates)

print("\nINTERVAL VALIDATION")
print("-" * 65)

duration = (
    df["timestamp_end_local"]
    - df["timestamp_start_local"]
).dt.total_seconds() / 60

print("Minimum duration (minutes):", duration.min())
print("Maximum duration (minutes):", duration.max())

overlaps = 0

for sensor_id, group in df.groupby("sensor_id"):
    group = group.sort_values("timestamp_start_local")

    previous_end = group["timestamp_end_local"].shift(1)

    overlaps += int(
        (
            group["timestamp_start_local"] < previous_end
        ).sum()
    )

print("Overlapping intervals:", overlaps)

print("\nDATE AND TIME VALIDATION")
print("-" * 65)

print("Earliest start:", df["timestamp_start_local"].min())
print("Latest start:", df["timestamp_start_local"].max())
print("Latest interval end:", df["timestamp_end_local"].max())

print(
    "Records outside selected date:",
    (
        (df["timestamp_start_local"] < pd.Timestamp(
            "2022-10-04 00:00:00", tz="Asia/Kolkata"
        ))
        |
        (df["timestamp_end_local"] > pd.Timestamp(
            "2022-10-05 00:00:00", tz="Asia/Kolkata"
        ))
    ).sum()
)

print("\nVALUE VALIDATION")
print("-" * 65)

print("Negative measurements:", (df["value"] < 0).sum())

print("\nPOLLUTANT STATISTICS")
print("-" * 65)

print(
    df.groupby("parameter")["value"]
    .agg(["count", "min", "max", "mean"])
    .to_string()
)

print("\nVALIDATION COMPLETED")