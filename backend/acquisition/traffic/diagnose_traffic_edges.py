
import os
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[3]

NETWORK_FILE = (
    PROJECT_ROOT / "backend/data/raw/real/roads/"
    "extracted/greater_noida.net.xml"
)

ROAD_DATA = (
    PROJECT_ROOT / "backend/data/processed/"
    "study_area_roads.csv"
)

# Load SUMO's Python tools
sumo_home = os.environ.get("SUMO_HOME")

if not sumo_home:
    raise EnvironmentError("SUMO_HOME is not configured.")

sys.path.append(str(Path(sumo_home) / "tools"))

import sumolib

print("\nTRAFFIC EDGE DIAGNOSTICS")
print("------------------------")

net = sumolib.net.readNet(str(NETWORK_FILE))
roads = pd.read_csv(ROAD_DATA)

network_edges = {
    edge.getID(): edge
    for edge in net.getEdges()
    if not edge.getFunction() == "internal"
}

print("Edges in SUMO network:", len(network_edges))
print("Records in road dataset:", len(roads))

for area, group in roads.groupby("area_name"):

    ids = group["road_edge_id"].astype(str).unique()

    found = [
        network_edges[edge_id]
        for edge_id in ids
        if edge_id in network_edges
    ]

    passenger_edges = [
        edge for edge in found
        if edge.allows("passenger")
    ]

    print("\nArea:", area)
    print("Road IDs in CSV:", len(ids))
    print("Matching SUMO edges:", len(found))
    print("Passenger-compatible edges:", len(passenger_edges))

    if found:
        print("Example edge IDs:",
              [edge.getID() for edge in found[:5]])

print("\nDIAGNOSTICS COMPLETED")
