import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]

CSV_FILE = ROOT / "backend/data/processed/study_area_roads_clean.csv"
NET_FILE = ROOT / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
OUT_FILE = ROOT / "backend/data/processed/roads/greater_noida_study_roads.geojson"

# Load study-area road records
with open(CSV_FILE, newline="", encoding="utf-8") as f:
    roads = list(csv.DictReader(f))

required_ids = {r["road_edge_id"] for r in roads}

# Read SUMO network
tree = ET.parse(NET_FILE)
network = tree.getroot()

location = network.find("location")
if location is None:
    raise RuntimeError("SUMO location metadata not found.")

offset_x, offset_y = map(float, location.get("netOffset").split(","))

# SUMO local coordinates -> UTM Zone 43N -> WGS84
transformer = Transformer.from_crs(
    "EPSG:32643", "EPSG:4326", always_xy=True
)

junctions = {}
for node in network.findall("junction"):
    if node.get("x") and node.get("y"):
        junctions[node.get("id")] = (
            float(node.get("x")),
            float(node.get("y"))
        )

features = []
matched = set()
approximated = 0

for edge in network.findall("edge"):
    edge_id = edge.get("id")

    if edge_id not in required_ids:
        continue

    shape = edge.get("shape")
    geometry_source = "edge_shape"

    # Check lane geometry if edge geometry is unavailable
    if not shape:
        lane = edge.find("lane")
        if lane is not None:
            shape = lane.get("shape")
            geometry_source = "lane_shape"

    # Parse explicit geometry
    if shape:
        points = [
            tuple(map(float, pair.split(",")))
            for pair in shape.split()
        ]
    else:
        # Approximate using junction endpoints
        start = junctions.get(edge.get("from"))
        end = junctions.get(edge.get("to"))

        if not start or not end:
            continue

        points = [start, end]
        geometry_source = "junction_endpoints_approximation"
        approximated += 1

    coordinates = []

    for x, y in points:
        # Convert SUMO coordinates to original UTM coordinates
        lon, lat = transformer.transform(
            x - offset_x,
            y - offset_y
        )
        coordinates.append([lon, lat])

    if len(coordinates) < 2:
        continue

    properties = {
        key: value
        for key, value in next(
            r for r in roads if r["road_edge_id"] == edge_id
        ).items()
    }
    properties["geometry_source"] = geometry_source

    features.append({
        "type": "Feature",
        "properties": properties,
        "geometry": {
            "type": "LineString",
            "coordinates": coordinates
        }
    })

    matched.add(edge_id)

missing = required_ids - matched

if missing:
    raise RuntimeError(
        f"{len(missing)} study roads could not be mapped. "
        "GeoJSON was not exported."
    )

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)

geojson = {
    "type": "FeatureCollection",
    "features": features
}

with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(geojson, f)

print("GEOJSON EXPORT SUCCESSFUL")
print("Roads exported:", len(features))
print("Approximated geometries:", approximated)
print("Output:", OUT_FILE)