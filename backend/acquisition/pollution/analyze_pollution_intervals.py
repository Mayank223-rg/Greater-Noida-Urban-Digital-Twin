
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

FILE = (
    ROOT /
    "backend/data/raw/real/pollution/"
    "greater_noida_pollution_20221004.csv"
)

df = pd.read_csv(FILE)

df["timestamp_start_local"] = pd.to_datetime(
    df["timestamp_start_local"]
)

df["timestamp_end_local"] = pd.to_datetime(
    df["timestamp_end_local"]
)

print("\nPOLLUTION TIMESTAMP INTERVAL ANALYSIS")
print("=" * 65)

for sensor_id, group in df.groupby("sensor_id"):

    group = group.sort_values("timestamp_start_local")

    starts = group["timestamp_start_local"]

    gaps = starts.diff().dt.total_seconds() / 60

    print("\nSensor:", sensor_id)
    print("Area:", group["area_name"].iloc[0])
    print("Pollutant:", group["parameter"].iloc[0])
    print("Total records:", len(group))

    print("\nStart-time minute distribution:")
    print(starts.dt.minute.value_counts().sort_index().to_string())

    print("\nTime difference between consecutive starts:")
    print(gaps.value_counts().sort_index().to_string())

    print("\nFirst 12 intervals:")

    display = group[
        [
            "timestamp_start_local",
            "timestamp_end_local",
            "value"
        ]
    ].head(12)

    print(display.to_string(index=False))

print("\nINTERVAL ANALYSIS COMPLETED")
