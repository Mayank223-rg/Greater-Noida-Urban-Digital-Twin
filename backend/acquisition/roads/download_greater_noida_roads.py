
import subprocess
import os
from pathlib import Path


# -----------------------------------------
# 1. PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

SUMO_HOME = os.environ.get("SUMO_HOME")

if not SUMO_HOME:
    raise EnvironmentError(
        "SUMO_HOME is not configured."
    )

OSM_GET = Path(SUMO_HOME) / "tools" / "osmGet.py"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "roads"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------
# 2. GREATER NOIDA BOUNDING BOX
# -----------------------------------------
# west, south, east, north
#
# Covers all four study areas and
# surrounding connecting roads.

BBOX = "77.43,28.43,77.55,28.58"


# -----------------------------------------
# 3. DOWNLOAD OPENSTREETMAP DATA
# -----------------------------------------

PREFIX = "greater_noida"


command = [
    "python",
    str(OSM_GET),
    "--bbox",
    BBOX,
    "--prefix",
    PREFIX,
    "--output-dir",
    str(OUTPUT_DIR),
    "--url",
    "https://overpass.kumi.systems/api/interpreter",
    "--retries",
    "5",
    "--retry-delay",
    "10",
    "--verbose"
]


print("\nDOWNLOADING GREATER NOIDA ROAD NETWORK")
print("---------------------------------------")

print("Bounding box:", BBOX)
print("Output directory:", OUTPUT_DIR)

try:

    subprocess.run(
        command,
        check=True
    )

    print("\nOSM DOWNLOAD PROCESS COMPLETED")

except subprocess.CalledProcessError as error:

    print("\nOSM DOWNLOAD FAILED")
    print(error)

    raise


# -----------------------------------------
# 4. CHECK DOWNLOADED FILES
# -----------------------------------------

print("\nDOWNLOADED FILES")
print("----------------")

for file in OUTPUT_DIR.glob("*"):

    print(file.name, "-", file.stat().st_size, "bytes")

print("\nROAD NETWORK DATA ACQUISITION FINISHED")
