
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_FILE = (
    PROJECT_ROOT / "backend/data/raw/real/roads/"
    "extracted/greater_noida.net.xml"
)

ROUTE_FILE = (
    PROJECT_ROOT / "backend/data/raw/synthetic/traffic/"
    "greater_noida_traffic.rou.xml"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "backend/data/processed/simulation"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------
# OUTPUT FILES
# -----------------------------------------

TRIPINFO_FILE = OUTPUT_DIR / "tripinfo.xml"
SUMMARY_FILE = OUTPUT_DIR / "simulation_summary.xml"
EDGE_DATA_FILE = OUTPUT_DIR / "edge_data.xml"
QUEUE_FILE = OUTPUT_DIR / "queue_data.xml"

ADDITIONAL_FILE = OUTPUT_DIR / "simulation_outputs.add.xml"


# -----------------------------------------
# VALIDATE INPUT FILES
# -----------------------------------------

print("\nGREATER NOIDA TRAFFIC SIMULATION")
print("--------------------------------")

for file in [NETWORK_FILE, ROUTE_FILE]:

    if not file.exists():
        raise FileNotFoundError(
            f"Required input file not found: {file}"
        )

    print("Input verified:", file.name)


# -----------------------------------------
# CREATE EDGE DATA CONFIGURATION
# -----------------------------------------

additional = ET.Element("additional")

ET.SubElement(
    additional,
    "edgeData",
    id="greater_noida_edge_data",
    file=str(EDGE_DATA_FILE),
    period="300",
    excludeEmpty="false",
    withInternal="false"
)

tree = ET.ElementTree(additional)
ET.indent(tree, space="    ")

tree.write(
    ADDITIONAL_FILE,
    encoding="utf-8",
    xml_declaration=True
)

print("\nEdge-data configuration created.")
print("Aggregation interval: 300 seconds")


# -----------------------------------------
# SUMO COMMAND
# -----------------------------------------

command = [
    "sumo",

    "--net-file", str(NETWORK_FILE),
    "--route-files", str(ROUTE_FILE),
    "--additional-files", str(ADDITIONAL_FILE),

    "--begin", "0",
    "--end", "86400",
    "--step-length", "1",

    "--tripinfo-output", str(TRIPINFO_FILE),
    "--summary-output", str(SUMMARY_FILE),
    "--queue-output", str(QUEUE_FILE),

    "--no-step-log", "true",
    "--duration-log.statistics", "true"
]


# -----------------------------------------
# RUN SIMULATION
# -----------------------------------------

print("\nStarting 24-hour SUMO simulation...")
print("Simulation duration: 86400 seconds")
print("Output interval: 300 seconds (5 minutes)")
print("\nPlease wait...\n")

result = subprocess.run(
    command,
    capture_output=True,
    text=True
)


# -----------------------------------------
# HANDLE ERRORS
# -----------------------------------------

if result.returncode != 0:

    print("\nSIMULATION FAILED")
    print("-----------------")
    print(result.stderr)

    sys.exit(result.returncode)


# -----------------------------------------
# DISPLAY RESULTS
# -----------------------------------------

print("\nSIMULATION COMPLETED SUCCESSFULLY")
print("----------------------------------")

if result.stdout.strip():
    print(result.stdout)

if result.stderr.strip():
    print("\nSUMO MESSAGES:")
    print(result.stderr)

print("\nGENERATED OUTPUT FILES")
print("----------------------")

for file in [
    TRIPINFO_FILE,
    SUMMARY_FILE,
    EDGE_DATA_FILE,
    QUEUE_FILE
]:

    if file.exists():

        size_mb = file.stat().st_size / (1024 * 1024)

        print(f"{file.name}: {size_mb:.2f} MB")

    else:

        print(f"{file.name}: NOT GENERATED")

print("\nSIMULATION PIPELINE FINISHED")
