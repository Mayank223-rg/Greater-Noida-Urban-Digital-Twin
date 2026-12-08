
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
import traci

ROOT = Path(__file__).resolve().parents[2]

NET = ROOT / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
ROUTES = ROOT / "backend/data/raw/synthetic/traffic/greater_noida_traffic.rou.xml"
OUTPUT = ROOT / "backend/data/processed/simulation/rl_junction_test_detailed.csv"

TLS_ID = "cluster_4223729219_9840476040"
END_TIME = 86400
AGGREGATION_INTERVAL = 60

# Identify incoming edges and lanes
network = ET.parse(NET).getroot()

incoming_edges = sorted({
    c.get("from")
    for c in network.findall("connection")
    if c.get("tl") == TLS_ID
})

if not incoming_edges:
    raise RuntimeError(f"No incoming edges found for {TLS_ID}")

# Create SUMO command
command = [
    "sumo",
    "--net-file", str(NET),
    "--route-files", str(ROUTES),
    "--begin", "0",
    "--end", str(END_TIME),
    "--step-length", "1",
    "--no-step-log", "true"
]

rows = []

bucket = None
bucket_data = None

def new_bucket(start):
    return {
        "time_start": start,
        "vehicle_samples": 0,
        "halting_samples": 0,
        "waiting_time_sum": 0.0,
        "max_vehicles": 0,
        "max_halting": 0
    }

try:
    print("Starting detailed junction monitoring...")
    print("Junction:", TLS_ID)
    print("Incoming edges:", len(incoming_edges))

    traci.start(command)

    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()

        current_time = int(traci.simulation.getTime())

        if current_time >= END_TIME:
            break

        interval_start = (
            current_time // AGGREGATION_INTERVAL
        ) * AGGREGATION_INTERVAL

        if bucket != interval_start:
            if bucket_data is not None:
                rows.append(bucket_data)

            bucket = interval_start
            bucket_data = new_bucket(bucket)

        vehicles = sum(
            traci.edge.getLastStepVehicleNumber(e)
            for e in incoming_edges
        )

        halting = sum(
            traci.edge.getLastStepHaltingNumber(e)
            for e in incoming_edges
        )

        waiting = sum(
            traci.edge.getWaitingTime(e)
            for e in incoming_edges
        )

        bucket_data["vehicle_samples"] += vehicles
        bucket_data["halting_samples"] += halting
        bucket_data["waiting_time_sum"] += waiting

        bucket_data["max_vehicles"] = max(
            bucket_data["max_vehicles"], vehicles
        )

        bucket_data["max_halting"] = max(
            bucket_data["max_halting"], halting
        )

    if bucket_data is not None:
        rows.append(bucket_data)

finally:
    if traci.isLoaded():
        traci.close()

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

fields = [
    "time_start",
    "vehicle_samples",
    "halting_samples",
    "waiting_time_sum",
    "max_vehicles",
    "max_halting"
]

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print("\nDETAILED JUNCTION TEST")
print("----------------------")
print("Samples:", len(rows))
print("Total vehicle-samples:", sum(r["vehicle_samples"] for r in rows))
print("Maximum vehicles:", max((r["max_vehicles"] for r in rows), default=0))
print("Maximum halting vehicles:", max((r["max_halting"] for r in rows), default=0))
print("Total accumulated waiting-time samples:", round(sum(r["waiting_time_sum"] for r in rows), 2))
print("CSV saved:", OUTPUT)
