
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "backend/data/processed/traffic_features/"
    / "greater_noida_traffic_ml.csv"
)

print("\nTRAFFIC TARGET ANALYSIS")
print("-----------------------")

df = pd.read_csv(
    FILE,
    usecols=[
        "area_name",
        "id",
        "interval_begin",
        "traffic_observed",
        "flow",
        "entered",
        "arrived",
        "speed_kmh",
        "density",
        "occupancy",
        "waitingTime",
        "timeLoss",
        "jamLengthInMeters"
    ]
)

active = df[df["traffic_observed"] == 1].copy()

print("\nACTIVE TRAFFIC RECORDS:", len(active))

print("\nACTIVE TRAFFIC STATISTICS")

columns = [
    "flow",
    "entered",
    "arrived",
    "speed_kmh",
    "density",
    "occupancy",
    "waitingTime",
    "timeLoss",
    "jamLengthInMeters"
]

print(
    active[columns]
    .describe()
    .round(3)
    .to_string()
)

print("\nAREA-WISE VEHICLE FLOW")

print(
    active.groupby("area_name")
    .agg(
        active_records=("flow", "count"),
        average_flow=("flow", "mean"),
        average_speed_kmh=("speed_kmh", "mean"),
        average_waiting_time=("waitingTime", "mean")
    )
    .round(3)
    .to_string()
)

print("\nTRAFFIC TARGET ANALYSIS COMPLETED")
