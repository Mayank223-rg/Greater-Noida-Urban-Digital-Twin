
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]

NET = ROOT / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"

PREFIX = (
    ROOT / "backend/data/raw/synthetic/traffic/multi_day/"
    "study_area_passenger_weights"
)

OUTPUT = (
    ROOT / "backend/data/raw/synthetic/traffic/multi_day/"
    "weekday_day01.trips.xml"
)

ROUTES = (
    ROOT / "backend/data/raw/synthetic/traffic/multi_day/"
    "weekday_day01.rou.xml"
)

RANDOM_TRIPS = Path(
    r"C:\Program Files (x86)\SUMO\tools\randomTrips.py"
)

DEMAND = 1720
SEED = 42

cmd = [
    sys.executable,
    str(RANDOM_TRIPS),
    "-n", str(NET),
    "-o", str(OUTPUT),
    "-r", str(ROUTES),
    "--weights-prefix", str(PREFIX),
    "--vehicle-class", "passenger",
    "--edge-permission", "passenger",
    "--begin", "0",
    "--end", "86400",
    "--period", str(86400 / DEMAND),
    "--seed", str(SEED),
    "--random-depart",
    "--min-distance", "100",
    "--maxtries", "1000",
]

print("GENERATING WEEKDAY TRAFFIC")
print("Target trips:", DEMAND)
print("Random seed:", SEED)

subprocess.run(cmd, check=True)

print("\nTRIP GENERATION COMPLETED")
print("Trips file:", OUTPUT)
print("Routes file:", ROUTES)
