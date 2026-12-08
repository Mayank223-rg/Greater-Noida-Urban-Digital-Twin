
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend" / "data" / "processed"
    / "traffic_features" / "greater_noida_traffic_ml.csv"
)

df = pd.read_csv(FILE)

print("\n===== TRAFFIC VOLUME AUDIT =====")

print("Total records:", len(df))
print("Unique roads:", df["id"].nunique())
print("Study areas:", df["area_name"].nunique())
print("Timestamp intervals:", df["timestamp_seconds"].nunique())

print("\n===== AREA-WISE TRAFFIC ACTIVITY =====")

print(
    df.groupby("area_name").agg(
        total_records=("id", "count"),
        active_records=("traffic_observed", "sum"),
        total_entered=("entered", "sum"),
        total_left=("left", "sum"),
        total_arrived=("arrived", "sum"),
        total_departed=("departed", "sum")
    ).to_string()
)

print("\n===== TRAFFIC VOLUME STATISTICS =====")

print(
    df[["flow", "entered", "left", "departed", "arrived"]]
    .describe()
    .round(3)
    .to_string()
)

print("\n===== RECORDS WITH POSITIVE ENTERED COUNTS =====")

print((df["entered"] > 0).sum())

print("\n===== TIME COVERAGE =====")

print(
    df.groupby("timestamp_seconds").agg(
        entered=("entered", "sum"),
        active_roads=("traffic_observed", "sum")
    ).head(10).to_string()
)

print("\n===== AUDIT COMPLETED =====")
