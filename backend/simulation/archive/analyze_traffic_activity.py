
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "backend/data/processed/traffic_features/"
    / "greater_noida_traffic_ml.csv"
)

print("\nTRAFFIC ACTIVITY ANALYSIS")
print("-------------------------")

df = pd.read_csv(FILE)

# Traffic activity by area
summary = (
    df.groupby("area_name")
    .agg(
        total_records=("traffic_observed", "size"),
        active_records=("traffic_observed", "sum"),
        unique_roads=("id", "nunique"),
        unique_intervals=("interval_begin", "nunique")
    )
)

summary["inactive_records"] = (
    summary["total_records"] - summary["active_records"]
)

summary["active_percentage"] = (
    summary["active_records"]
    / summary["total_records"] * 100
).round(2)

print("\nAREA-WISE TRAFFIC ACTIVITY")
print(summary.to_string())

# Traffic activity by five-minute interval
interval_summary = (
    df.groupby("interval_begin")
    .agg(
        active_edges=("traffic_observed", "sum"),
        total_edges=("id", "nunique")
    )
)

interval_summary["active_percentage"] = (
    interval_summary["active_edges"]
    / interval_summary["total_edges"] * 100
).round(2)

print("\nFIRST 10 TIME INTERVALS")
print(interval_summary.head(10).to_string())

print("\nBUSIEST TIME INTERVALS")
print(
    interval_summary
    .sort_values("active_edges", ascending=False)
    .head(10)
    .to_string()
)

print("\nTRAFFIC ACTIVITY ANALYSIS COMPLETED")
