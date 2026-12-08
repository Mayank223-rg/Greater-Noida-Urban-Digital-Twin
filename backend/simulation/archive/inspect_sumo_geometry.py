
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

NETWORK_FILE = ROOT / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
ROADS_FILE = ROOT / "backend/data/processed/study_area_roads_clean.csv"

print("\n========== SUMO GEOMETRY INSPECTION ==========")

roads = pd.read_csv(ROADS_FILE, dtype={"road_edge_id": str})
study_edge_ids = set(roads["road_edge_id"].astype(str))

print("Study area roads:", len(study_edge_ids))

total_edges = 0
matched_edges = 0
with_shape = 0
without_shape = 0
edge_samples = []
junction_samples = []
location_info = {}

for event, element in ET.iterparse(NETWORK_FILE, events=("start", "end")):

    if event == "start" and element.tag == "location":
        location_info = element.attrib.copy()

    elif event == "end":

        if element.tag == "edge":
            total_edges += 1
            edge_id = element.get("id")

            if edge_id in study_edge_ids:
                matched_edges += 1
                shape = element.get("shape")

                if shape:
                    with_shape += 1
                else:
                    without_shape += 1

                if len(edge_samples) < 5:
                    edge_samples.append({
                        "id": edge_id,
                        "from": element.get("from"),
                        "to": element.get("to"),
                        "shape": shape,
                        "lanes": len(element.findall("lane"))
                    })

            element.clear()

        elif element.tag == "junction" and len(junction_samples) < 5:
            junction_samples.append({
                "id": element.get("id"),
                "x": element.get("x"),
                "y": element.get("y")
            })
            element.clear()

        else:
            element.clear()

print("\n========== EDGE MATCHING ==========")
print("Total SUMO edges:", total_edges)
print("Matched study roads:", matched_edges)
print("Matched edges with shape:", with_shape)
print("Matched edges without shape:", without_shape)
print("Unmatched study roads:", len(study_edge_ids) - matched_edges)

print("\n========== SUMO LOCATION METADATA ==========")
print(location_info)

print("\n========== MATCHED EDGE SAMPLES ==========")
for item in edge_samples:
    print(item)

print("\n========== JUNCTION SAMPLES ==========")
for item in junction_samples:
    print(item)

print("\nGEOMETRY INSPECTION COMPLETED")
