import pandas as pd

FILE = "backend/data/processed/traffic_features/greater_noida_traffic_ml.csv"

columns = [
    "interval_begin", "hour", "minute", "day_segment",
    "id", "area_name", "road_length_m", "speed_limit_mps",
    "lane_count", "distance_from_area_m", "traffic_observed",
    "speed_kmh", "flow", "density", "occupancy",
    "waitingTime", "timeLoss"
]

df = pd.read_csv(FILE, usecols=columns)

active = df[df["traffic_observed"] == 1].copy()

print("\n========== DATASET SUMMARY ==========")
print("Total records:", len(df))
print("Active records:", len(active))
print("Inactive records:", len(df) - len(active))
print("Unique roads:", df["id"].nunique())
print("Unique intervals:", df["interval_begin"].nunique())

print("\n========== SPEED TARGET ==========")
print(active["speed_kmh"].describe().round(3))
print("Missing speed:", active["speed_kmh"].isna().sum())
print("Zero speed:", (active["speed_kmh"] == 0).sum())

print("\n========== ACTIVE RECORDS BY AREA ==========")
print(active.groupby("area_name").agg(
    records=("speed_kmh", "count"),
    average_speed=("speed_kmh", "mean"),
    average_flow=("flow", "mean")
).round(3))

print("\n========== ACTIVE RECORDS BY HOUR ==========")
print(active.groupby("hour").agg(
    records=("speed_kmh", "count"),
    average_speed=("speed_kmh", "mean"),
    average_flow=("flow", "mean")
).round(3).to_string())

print("\n========== TARGET MISSING VALUES ==========")
print(active[["speed_kmh", "flow", "density", "occupancy",
              "waitingTime", "timeLoss"]].isna().sum())

print("\n========== SPEED LIMIT CHECK ==========")
active["speed_limit_kmh"] = active["speed_limit_mps"] * 3.6
print("Records above speed limit:",
      (active["speed_kmh"] > active["speed_limit_kmh"]).sum())

print("\nDIAGNOSTIC COMPLETED")
