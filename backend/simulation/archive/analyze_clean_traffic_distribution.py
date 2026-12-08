
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_traffic_ml_clean.csv"
)

df = pd.read_csv(FILE)

print("\nTRAFFIC DISTRIBUTION ANALYSIS")
print("--------------------------------")

# Area-wise activity
print("\nAREA-WISE ACTIVITY")

area_stats = df.groupby("area_name").agg(
    total_records=("id", "size"),
    active_records=("simulation_active", "sum"),
    unique_roads=("id", "nunique")
)

area_stats["active_percentage"] = (
    area_stats["active_records"]
    / area_stats["total_records"] * 100
)

print(area_stats.round(2).to_string())

# Hour-wise activity
print("\nHOUR-WISE ACTIVITY")

hour_stats = df.groupby("hour").agg(
    total_records=("id", "size"),
    active_records=("simulation_active", "sum")
)

hour_stats["active_percentage"] = (
    hour_stats["active_records"]
    / hour_stats["total_records"] * 100
)

print(hour_stats.round(2).to_string())

# Road-wise activity
print("\nROAD ACTIVITY SUMMARY")

road_stats = df.groupby(["area_name", "id"]).agg(
    active_intervals=("simulation_active", "sum"),
    total_intervals=("simulation_active", "size")
)

print("\nRoads with zero activity:",
      (road_stats["active_intervals"] == 0).sum())

print("Roads with activity:",
      (road_stats["active_intervals"] > 0).sum())

print("\nTRAFFIC DISTRIBUTION ANALYSIS COMPLETED")
