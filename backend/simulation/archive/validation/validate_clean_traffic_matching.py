
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

ROAD_FILE = ROOT / "backend/data/processed/study_area_roads_clean.csv"

TRAFFIC_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_study_area_traffic.csv"
)

print("\nCLEAN ROAD AND TRAFFIC MATCHING")
print("--------------------------------")

roads = pd.read_csv(ROAD_FILE, dtype={"road_edge_id": str})

traffic = pd.read_csv(
    TRAFFIC_FILE,
    dtype={"id": str},
    usecols=["id", "interval_begin", "speed", "flow"]
)

clean_ids = set(roads["road_edge_id"].astype(str))
traffic_ids = set(traffic["id"].astype(str))

matched = clean_ids.intersection(traffic_ids)
unmatched = clean_ids - traffic_ids

print("Clean road segments:", len(clean_ids))
print("Unique traffic edge IDs:", len(traffic_ids))
print("Matched road segments:", len(matched))
print("Unmatched road segments:", len(unmatched))

print(
    "\nClean road matching percentage:",
    round(len(matched) / len(clean_ids) * 100, 2),
    "%"
)

print("\nTraffic records for matched roads:")

matched_records = traffic[
    traffic["id"].astype(str).isin(matched)
]

print("Matched traffic records:", len(matched_records))

print("\nMatching validation completed.")
