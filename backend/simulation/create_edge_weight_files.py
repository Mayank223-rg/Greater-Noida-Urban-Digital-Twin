
from pathlib import Path
import xml.etree.ElementTree as ET
import sumolib

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
)

EDGE_LIST_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/synthetic/traffic/multi_day/"
      "study_area_edges.txt"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend/data/raw/synthetic/traffic/multi_day"
)

WEIGHT_PREFIX = OUTPUT_DIR / "study_area_passenger_weights"

# --------------------------------------------------
# LOAD NETWORK AND STUDY AREA EDGES
# --------------------------------------------------

print("\nLOADING SUMO NETWORK...")

net = sumolib.net.readNet(str(NETWORK_FILE))

network_edges = {
    edge.getID(): edge
    for edge in net.getEdges()
}

study_edges = [
    line.strip()
    for line in EDGE_LIST_FILE.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

if len(study_edges) != len(set(study_edges)):
    raise ValueError("Duplicate IDs found in study-area edge list.")

# --------------------------------------------------
# VALIDATE EDGE PERMISSIONS
# --------------------------------------------------

missing = [
    edge_id for edge_id in study_edges
    if edge_id not in network_edges
]

passenger_edges = sorted(
    edge_id
    for edge_id in study_edges
    if edge_id in network_edges
    and network_edges[edge_id].allows("passenger")
)

blocked_edges = sorted(
    edge_id
    for edge_id in study_edges
    if edge_id in network_edges
    and not network_edges[edge_id].allows("passenger")
)

if missing:
    raise ValueError(f"Missing network edges: {len(missing)}")

if not passenger_edges:
    raise ValueError("No passenger-accessible edges found.")

# --------------------------------------------------
# CREATE WEIGHT FILES
# --------------------------------------------------

def create_weight_file(suffix, edge_ids):
    root = ET.Element("weights")

    for edge_id in edge_ids:
        ET.SubElement(
            root,
            "edge",
            {
                "id": edge_id,
                "value": "1"
            }
        )

    tree = ET.ElementTree(root)

    output_file = Path(str(WEIGHT_PREFIX) + suffix)

    tree.write(
        output_file,
        encoding="utf-8",
        xml_declaration=True
    )

    print(f"Created: {output_file.name}")
    return output_file


OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

src_file = create_weight_file(".src.xml", passenger_edges)
dst_file = create_weight_file(".dst.xml", passenger_edges)
via_file = create_weight_file(".via.xml", passenger_edges)

# --------------------------------------------------
# VALIDATE GENERATED XML FILES
# --------------------------------------------------

for file_path in [src_file, dst_file, via_file]:

    tree = ET.parse(file_path)

    generated_ids = {
        edge.attrib["id"]
        for edge in tree.getroot().findall("edge")
    }

    if generated_ids != set(passenger_edges):
        raise ValueError(
            f"Validation failed for {file_path.name}"
        )

    print(
        f"VALIDATED {file_path.name}: "
        f"{len(generated_ids)} edges"
    )

# --------------------------------------------------
# FINAL SUMMARY
# --------------------------------------------------

print("\n" + "=" * 50)
print("EDGE WEIGHT GENERATION COMPLETED")
print("=" * 50)

print("Total study-area edges:", len(study_edges))
print("Passenger-accessible edges:", len(passenger_edges))
print("Non-passenger edges:", len(blocked_edges))
print("Missing network edges:", len(missing))

print("Weight files created: 3")
print("Edges in each weight file:", len(passenger_edges))

print("\nSTATUS: SUCCESS")
