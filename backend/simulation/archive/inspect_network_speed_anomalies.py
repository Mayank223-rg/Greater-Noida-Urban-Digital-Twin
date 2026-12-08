
import pandas as pd
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ROADS_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/study_area_roads.csv"
)

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/real/roads/extracted/"
    / "greater_noida.net.xml"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/"
    / "network_speed_anomaly_details.csv"
)

print("\nSUMO NETWORK SPEED INVESTIGATION")
print("--------------------------------")

# Load road reference data
df = pd.read_csv(ROADS_FILE)

df["speed_limit_kmh"] = df["speed_limit_mps"] * 3.6

# Only inspect genuinely unusual values
suspects = df[df["speed_limit_kmh"] > 110].copy()

# Load SUMO network
root = ET.parse(NETWORK_FILE).getroot()

network_edges = {}

for edge in root.findall("edge"):

    edge_id = edge.get("id")

    if edge_id is None or edge.get("function") == "internal":
        continue

    lanes = edge.findall("lane")

    speeds = [
        float(lane.get("speed"))
        for lane in lanes
        if lane.get("speed") is not None
    ]

    network_edges[edge_id] = {
        "network_edge_id": edge_id,
        "network_lane_count": len(lanes),
        "network_speed_mps": max(speeds) if speeds else None,
        "network_speed_kmh": (
            max(speeds) * 3.6 if speeds else None
        ),
        "network_type": edge.get("type"),
    }

# Match road records to SUMO network
details = []

for _, row in suspects.iterrows():

    edge_id = str(row["road_edge_id"])

    network_data = network_edges.get(edge_id, {})

    details.append({
        "area_name": row["area_name"],
        "road_edge_id": edge_id,
        "road_length_m": row["road_length_m"],
        "csv_speed_limit_kmh": row["speed_limit_kmh"],
        "csv_lane_count": row["lane_count"],
        **network_data
    })

result = pd.DataFrame(details)

print("\nSuspicious road segments:", len(result))
print("\nNetwork comparison:")

print(result.to_string(index=False))

result.to_csv(OUTPUT_FILE, index=False)

print("\nSaved:", OUTPUT_FILE)
print("\nNETWORK SPEED INVESTIGATION COMPLETED")
