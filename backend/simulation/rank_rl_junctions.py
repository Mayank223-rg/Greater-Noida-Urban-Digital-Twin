
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
import traci

ROOT = Path(__file__).resolve().parents[2]

NET = ROOT / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
ROUTES = ROOT / "backend/data/raw/synthetic/traffic/greater_noida_traffic.rou.xml"
OUTPUT = ROOT / "backend/data/processed/simulation/rl_junction_ranking.csv"

END_TIME = 86400

# Read all traffic-light controllers and their incoming edges.
network = ET.parse(NET).getroot()

tls_ids = [x.get("id") for x in network.findall("tlLogic")]

tls_edges = defaultdict(set)

for connection in network.findall("connection"):
    tls = connection.get("tl")
    edge = connection.get("from")

    if tls in tls_ids and edge:
        tls_edges[tls].add(edge)

tls_ids = [tls for tls in tls_ids if tls_edges[tls]]

all_edges = sorted(set().union(*tls_edges.values()))

# Initialize metrics.
metrics = {}

for tls in tls_ids:
    metrics[tls] = {
        "junction_id": tls,
        "incoming_edges": len(tls_edges[tls]),
        "vehicle_samples": 0,
        "halting_samples": 0,
        "waiting_time_sample_sum": 0.0,
        "active_seconds": 0,
        "max_vehicles": 0,
        "max_halting": 0
    }

command = [
    "sumo",
    "--net-file", str(NET),
    "--route-files", str(ROUTES),
    "--begin", "0",
    "--end", str(END_TIME),
    "--step-length", "1",
    "--no-step-log", "true"
]

print("STARTING TRAFFIC-LIGHT JUNCTION RANKING")
print("---------------------------------------")
print("Controllers:", len(tls_ids))
print("Unique incoming edges:", len(all_edges))

try:
    traci.start(command)

    while (
        traci.simulation.getTime() < END_TIME
        and traci.simulation.getMinExpectedNumber() > 0
    ):
        traci.simulationStep()

        # Measure each unique edge once per simulation step.
        edge_values = {}

        for edge in all_edges:
            edge_values[edge] = (
                traci.edge.getLastStepVehicleNumber(edge),
                traci.edge.getLastStepHaltingNumber(edge),
                traci.edge.getWaitingTime(edge)
            )

        # Aggregate measurements for each junction.
        for tls in tls_ids:
            data = metrics[tls]

            vehicles = sum(
                edge_values[e][0] for e in tls_edges[tls]
            )

            halting = sum(
                edge_values[e][1] for e in tls_edges[tls]
            )

            waiting = sum(
                edge_values[e][2] for e in tls_edges[tls]
            )

            data["vehicle_samples"] += vehicles
            data["halting_samples"] += halting
            data["waiting_time_sample_sum"] += waiting

            if vehicles > 0:
                data["active_seconds"] += 1

            data["max_vehicles"] = max(
                data["max_vehicles"], vehicles
            )

            data["max_halting"] = max(
                data["max_halting"], halting
            )

finally:
    if traci.isLoaded():
        traci.close()

# Rank by actual traffic activity, then queue activity.
results = sorted(
    metrics.values(),
    key=lambda x: (
        x["vehicle_samples"],
        x["halting_samples"],
        x["max_vehicles"]
    ),
    reverse=True
)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

fields = [
    "rank",
    "junction_id",
    "incoming_edges",
    "vehicle_samples",
    "active_seconds",
    "max_vehicles",
    "halting_samples",
    "max_halting",
    "waiting_time_sample_sum"
]

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for rank, row in enumerate(results, start=1):
        writer.writerow({
            "rank": rank,
            **row
        })

print("\nTOP 10 TRAFFIC-LIGHT JUNCTIONS")
print("--------------------------------")

for rank, row in enumerate(results[:10], start=1):
    print(
        f"{rank}. {row['junction_id']} | "
        f"Vehicle-samples: {row['vehicle_samples']} | "
        f"Active seconds: {row['active_seconds']} | "
        f"Max vehicles: {row['max_vehicles']} | "
        f"Max queue: {row['max_halting']}"
    )

print("\nRanking saved:", OUTPUT)
print("Total junctions ranked:", len(results))
