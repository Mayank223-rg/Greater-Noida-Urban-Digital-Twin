
import os
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[3]

NETWORK_FILE = (
    PROJECT_ROOT / "backend/data/raw/real/roads/"
    "extracted/greater_noida.net.xml"
)

ROAD_FILE = (
    PROJECT_ROOT / "backend/data/processed/"
    "study_area_roads.csv"
)

sys.path.append(
    str(Path(os.environ["SUMO_HOME"]) / "tools")
)

import sumolib

print("\nSUMO SHORTEST-PATH TEST")
print("-----------------------")

net = sumolib.net.readNet(str(NETWORK_FILE))
roads = pd.read_csv(ROAD_FILE)

area = roads[roads["area_name"] == "Pari Chowk"]

valid_edges = []

for edge_id in area["road_edge_id"].astype(str).unique():

    try:
        edge = net.getEdge(edge_id)

        if edge.allows("passenger"):
            valid_edges.append(edge)

    except Exception:
        continue

print("Passenger-compatible edges:", len(valid_edges))

origin = valid_edges[0]
destination = valid_edges[1]

print("Origin:", origin.getID())
print("Destination:", destination.getID())

result = net.getShortestPath(
    origin,
    destination,
    vClass="passenger"
)

if result is None or result[0] is None:
    print("\nNo valid path found between test edges.")

else:
    path, distance = result

    print("\nVALID PATH FOUND")
    print("Number of edges:", len(path))
    print("Path distance (metres):", round(distance, 2))
    print("Shortest-path function working.")

print("\nTEST COMPLETED")
