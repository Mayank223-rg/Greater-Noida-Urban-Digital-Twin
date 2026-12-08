
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "backend/data/processed/traffic_features/"
    / "greater_noida_traffic_ml.csv"
)

print("\nTRAFFIC DATA QUALITY AUDIT")
print("--------------------------")

df = pd.read_csv(
    FILE,
    usecols=[
        "area_name",
        "id",
        "interval_begin",
        "traffic_observed",
        "speed",
        "speed_limit_mps",
        "flow",
        "entered",
        "density",
        "occupancy",
        "waitingTime",
        "sampledSeconds"
    ]
)

active = df[df["traffic_observed"] == 1].copy()

# Convert speeds to km/h
active["speed_kmh"] = active["speed"] * 3.6

active["speed_limit_kmh"] = (
    active["speed_limit_mps"] * 3.6
)

# Compare actual simulated speed with road speed limit
active["speed_limit_ratio"] = (
    active["speed"] / active["speed_limit_mps"]
)

print("\nSPEED SUMMARY")
print(
    active[
        ["speed_kmh", "speed_limit_kmh"]
    ].describe().round(2).to_string()
)

print("\nSPEED LIMIT CHECK")

above_limit = active[
    active["speed"] > active["speed_limit_mps"] * 1.05
]

print("Active records:", len(active))
print("Records exceeding speed limit by over 5%:", len(above_limit))

if len(active):
    print(
        "Percentage exceeding limit:",
        round(len(above_limit) / len(active) * 100, 2),
        "%"
    )

print("\nHIGHEST SPEED OBSERVATIONS")

print(
    active.nlargest(10, "speed_kmh")[
        [
            "area_name",
            "id",
            "interval_begin",
            "speed_kmh",
            "speed_limit_kmh"
        ]
    ].to_string(index=False)
)

print("\nFLOW AND ENTRY CHECK")

active["estimated_flow_from_entries"] = (
    active["entered"] * 3600 / 300
)

print(
    active[
        ["flow", "estimated_flow_from_entries"]
    ].describe().round(2).to_string()
)

print("\nMISSING VALUE CHECK")

for column in [
    "speed",
    "flow",
    "density",
    "occupancy",
    "waitingTime"
]:
    print(column, ":", active[column].isna().sum())

print("\nTRAFFIC QUALITY AUDIT COMPLETED")
