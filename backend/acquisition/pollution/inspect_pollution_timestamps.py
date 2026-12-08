
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

FILE_PATH = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "pollution"
    / "greater_noida_pollution_hourly.csv"
)

df = pd.read_csv(FILE_PATH)

# Convert timestamps
df["period_end_utc"] = pd.to_datetime(
    df["period_end_utc"],
    utc=True
)

print("\nFIRST 5 RECORDS")
print(df.head().to_string(index=False))

print("\nLAST 5 RECORDS")
print(df.tail().to_string(index=False))

print("\nHOURLY GAP ANALYSIS")
print("-------------------")

for (station, pollutant), group in df.groupby(
    ["station", "pollutant"]
):

    group = group.sort_values("period_end_utc")

    timestamps = group["period_end_utc"]

    differences = timestamps.diff()

    missing_hours = (
        differences.gt(pd.Timedelta(hours=1))
    )

    gap_count = int(missing_hours.sum())

    missing_hour_estimate = int(
        (
            differences[missing_hours]
            / pd.Timedelta(hours=1)
        ).sub(1).sum()
    )

    print(f"\nStation: {station}")
    print(f"Pollutant: {pollutant}")
    print(f"Records: {len(group)}")
    print(f"Missing values: {group['value'].isna().sum()}")
    print(f"Time gaps detected: {gap_count}")
    print(f"Estimated missing hours: {missing_hour_estimate}")

    print(
        "Largest time difference:",
        differences.max()
    )

print("\nINSPECTION COMPLETED")
