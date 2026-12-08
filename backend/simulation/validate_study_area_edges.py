
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
import sys

# Project paths
ROOT = Path(__file__).resolve().parents[2]

EDGE_FILE = (
    ROOT / "backend/data/raw/synthetic/traffic/multi_day/"
    "study_area_edges.txt"
)

# Pass SUMO network path as command-line argument
if len(sys.argv) < 2:
    print("Usage: python validate_study_area_edges.py <network_file>")
    sys.exit(1)

NET_FILE = Path(sys.argv[1])

print("\n========== SUMO EDGE VALIDATION ==========\n")

# Check files
if not EDGE_FILE.exists():
    raise FileNotFoundError(EDGE_FILE)

if not NET_FILE.exists():
    raise FileNotFoundError(NET_FILE)

# Read study-area edge IDs
with open(EDGE_FILE, "r", encoding="utf-8") as f:
    edge_list = [line.strip() for line in f if line.strip()]

edge_counter = Counter(edge_list)
study_edges = set(edge_list)
duplicates = [e for e, count in edge_counter.items() if count > 1]

# Extract all edge IDs from SUMO network
network_edges = set()

for event, element in ET.iterparse(NET_FILE, events=("end",)):
    if element.tag == "edge":
        edge_id = element.get("id")
        if edge_id:
            network_edges.add(edge_id)

    element.clear()

# Compare
missing_edges = study_edges - network_edges
extra_edges = network_edges - study_edges

matched_edges = study_edges & network_edges

coverage = (
    len(matched_edges) / len(study_edges) * 100
    if study_edges else 0
)

# Results
print(f"Study-area edge records : {len(edge_list)}")
print(f"Unique study-area edges : {len(study_edges)}")
print(f"SUMO network edges      : {len(network_edges)}")
print(f"Matched edges           : {len(matched_edges)}")
print(f"Missing edges           : {len(missing_edges)}")
print(f"Extra network edges     : {len(extra_edges)}")
print(f"Duplicate IDs           : {len(duplicates)}")
print(f"Edge coverage            : {coverage:.2f}%")

# Save report
REPORT = ROOT / "backend/data/processed/traffic_features/"
REPORT.mkdir(parents=True, exist_ok=True)

report_file = REPORT / "study_area_edge_validation.txt"

with open(report_file, "w", encoding="utf-8") as f:
    f.write("SUMO STUDY AREA EDGE VALIDATION\n")
    f.write("=" * 40 + "\n")
    f.write(f"Study records: {len(edge_list)}\n")
    f.write(f"Unique study edges: {len(study_edges)}\n")
    f.write(f"Network edges: {len(network_edges)}\n")
    f.write(f"Matched edges: {len(matched_edges)}\n")
    f.write(f"Missing edges: {len(missing_edges)}\n")
    f.write(f"Extra edges: {len(extra_edges)}\n")
    f.write(f"Duplicates: {len(duplicates)}\n")
    f.write(f"Coverage: {coverage:.2f}%\n")

    f.write("\nMISSING EDGES:\n")
    for edge in sorted(missing_edges):
        f.write(edge + "\n")

    f.write("\nDUPLICATE EDGES:\n")
    for edge in sorted(duplicates):
        f.write(edge + "\n")

print("\nReport saved to:", report_file)

if not missing_edges and not duplicates:
    print("\nVALIDATION PASSED!")
else:
    print("\nVALIDATION NEEDS ATTENTION!")
