import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

INPUT_FILE = (
    ROOT / "backend/data/raw/real/pollution/"
    "greater_noida_pollution_20221004.csv"
)

OUTPUT_DIR = ROOT / "backend/data/processed/pollution_features"
OUTPUT_FILE = OUTPUT_DIR / "greater_noida_pollution_hourly_20221004.csv"

START_DATE = pd.Timestamp("2022-10-04 00:00:00", tz="Asia/Kolkata")
END_DATE = pd.Timestamp("2022-10-05 00:00:00", tz="Asia/Kolkata")


def main():
    df = pd.read_csv(INPUT_FILE)

    df["timestamp_start_local"] = pd.to_datetime(
        df["timestamp_start_local"]
    )
    df["timestamp_end_local"] = pd.to_datetime(
        df["timestamp_end_local"]
    )

    print("\nBUILDING HOURLY POLLUTION DATASET")
    print("=" * 65)

    print("Raw records:", len(df))

    # Keep only full 60-minute intervals within 4 October 2022.
    # Use exact-hour start times to avoid overlapping windows.
    clean = df[
        (df["timestamp_start_local"] >= START_DATE)
        & (df["timestamp_end_local"] <= END_DATE)
        & (df["timestamp_start_local"].dt.minute == 0)
        & (df["timestamp_start_local"].dt.second == 0)
    ].copy()

    clean = clean.sort_values(
        ["sensor_id", "timestamp_start_local"]
    ).reset_index(drop=True)

    # Verify that selected intervals do not overlap per sensor.
    overlap_count = 0

    for sensor_id, group in clean.groupby("sensor_id"):
        group = group.sort_values("timestamp_start_local")

        previous_end = group["timestamp_end_local"].shift(1)

        overlaps = (
            group["timestamp_start_local"] < previous_end
        ).sum()

        overlap_count += int(overlaps)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    clean.to_csv(OUTPUT_FILE, index=False)

    print("\nCLEAN DATASET SUMMARY")
    print("-" * 65)
    print("Clean records:", len(clean))
    print("Unique sensors:", clean["sensor_id"].nunique())
    print("Unique pollutants:", clean["parameter"].nunique())
    print("Unique study areas:", clean["area_name"].nunique())
    print("Overlapping intervals:", overlap_count)

    print("\nRECORDS PER SENSOR")
    print("-" * 65)

    if not clean.empty:
        print(
            clean.groupby(
                ["area_name", "parameter", "sensor_id"]
            ).size().to_string()
        )

    print("\nRECORDS PER AREA")
    print("-" * 65)

    if not clean.empty:
        print(clean.groupby("area_name").size().to_string())

    print("\nTIME COVERAGE")
    print("-" * 65)

    for sensor_id, group in clean.groupby("sensor_id"):
        group = group.sort_values("timestamp_start_local")

        print(
            f"Sensor {sensor_id}: "
            f"{group['timestamp_start_local'].min()} "
            f"to {group['timestamp_end_local'].max()} "
            f"({len(group)} records)"
        )

    print("\nOutput file:")
    print(OUTPUT_FILE)

    print("\nHOURLY POLLUTION DATASET BUILD COMPLETED")


if __name__ == "__main__":
    main()