
import os
import sys
import random
import shutil
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import datetime

import pandas as pd


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

ROAD_DATA = (
    PROJECT_ROOT / "backend" / "data" / "processed"
    / "study_area_roads.csv"
)

NETWORK_FILE = (
    PROJECT_ROOT / "backend" / "data" / "raw"
    / "real" / "roads" / "extracted"
    / "greater_noida.net.xml"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "backend" / "data" / "raw"
    / "synthetic" / "traffic"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "greater_noida_traffic.trips.xml"

REJECTION_FILE = OUTPUT_DIR / "rejected_traffic_pairs.csv"

RANDOM_SEED = 42
BASE_TRIPS_PER_HOUR = 20

LOCAL_TRIP_RATIO = 0.70
CROSS_AREA_TRIP_RATIO = 0.30

MAX_ATTEMPTS_PER_TRIP = 15


# -----------------------------------------
# SUMO TOOLS
# -----------------------------------------

sumo_home = os.environ.get("SUMO_HOME")

if not sumo_home:
    raise EnvironmentError("SUMO_HOME is not configured.")

sys.path.append(str(Path(sumo_home) / "tools"))

import sumolib


# -----------------------------------------
# HOURLY TRAFFIC PROFILE
# -----------------------------------------

def demand_multiplier(hour):

    if 7 <= hour <= 9:
        return 1.5

    if 17 <= hour <= 20:
        return 1.6

    if 10 <= hour <= 16:
        return 1.0

    if 21 <= hour <= 22:
        return 0.6

    return 0.3


# -----------------------------------------
# SHORTEST-PATH CHECK
# -----------------------------------------

def check_valid_path(network, origin, destination, cache):

    key = (origin.getID(), destination.getID())

    if key in cache:
        return cache[key]

    result = network.getShortestPath(
        origin,
        destination,
        vClass="passenger"
    )

    valid = (
        result is not None
        and result[0] is not None
        and len(result[0]) >= 2
    )

    cache[key] = valid

    return valid


# -----------------------------------------
# MAIN GENERATOR
# -----------------------------------------

def main():

    random.seed(RANDOM_SEED)

    print("\nGREATER NOIDA COMBINED TRAFFIC GENERATOR")
    print("----------------------------------------")

    if not ROAD_DATA.exists():
        raise FileNotFoundError(ROAD_DATA)

    if not NETWORK_FILE.exists():
        raise FileNotFoundError(NETWORK_FILE)

    # Preserve the previous trip file.
    if OUTPUT_FILE.exists():

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        backup_file = OUTPUT_DIR / (
            f"greater_noida_traffic_backup_{timestamp}.xml"
        )

        shutil.copy2(OUTPUT_FILE, backup_file)

        print("Previous trip file backed up:", backup_file)

    roads = pd.read_csv(ROAD_DATA)

    print("\nLoading SUMO network...")

    network = sumolib.net.readNet(str(NETWORK_FILE))

    # Build passenger-compatible edge lookup.
    network_edges = {
        edge.getID(): edge
        for edge in network.getEdges()
        if edge.allows("passenger")
        and edge.getFunction() != "internal"
    }

    # -------------------------------------
    # BUILD AREA EDGE LISTS
    # -------------------------------------

    area_edges = {}

    area_codes = {
        "Knowledge Park III": "A1",
        "Knowledge Park V": "A2",
        "Pari Chowk": "A3",
        "Surajpur": "A4"
    }

    for area_name, group in roads.groupby("area_name"):

        edge_ids = group["road_edge_id"].astype(str).unique()

        valid_edges = [
            network_edges[edge_id]
            for edge_id in edge_ids
            if edge_id in network_edges
        ]

        if len(valid_edges) < 2:
            print("Insufficient edges:", area_name)
            continue

        area_edges[area_name] = valid_edges

        print(
            f"{area_name}: "
            f"{len(valid_edges)} passenger-compatible edges"
        )

    area_names = list(area_edges.keys())

    if len(area_names) < 2:
        raise RuntimeError(
            "At least two study areas are required."
        )

    # -------------------------------------
    # GENERATE CONNECTED TRIPS
    # -------------------------------------

    trips = []
    rejected_pairs = []

    path_cache = {}

    statistics = {}

    for origin_area in area_names:

        statistics[origin_area] = {
            "requested": 0,
            "accepted_local": 0,
            "accepted_cross_area": 0,
            "rejected": 0
        }

        origin_edges = area_edges[origin_area]

        area_code = area_codes.get(origin_area, "AX")

        for hour in range(24):

            hourly_count = round(
                BASE_TRIPS_PER_HOUR * demand_multiplier(hour)
            )

            for index in range(hourly_count):

                statistics[origin_area]["requested"] += 1

                is_cross_area = (
                    random.random() < CROSS_AREA_TRIP_RATIO
                )

                if is_cross_area:

                    destination_area = random.choice([
                        name for name in area_names
                        if name != origin_area
                    ])

                else:

                    destination_area = origin_area

                destination_edges = area_edges[destination_area]

                accepted = False

                for attempt in range(MAX_ATTEMPTS_PER_TRIP):

                    origin = random.choice(origin_edges)

                    destination = random.choice(
                        destination_edges
                    )

                    if origin.getID() == destination.getID():
                        continue

                    if check_valid_path(
                        network,
                        origin,
                        destination,
                        path_cache
                    ):

                        departure = (
                            hour * 3600
                            + random.uniform(0, 3599)
                        )

                        trip_id = (
                            f"{area_code}_{hour:02d}_{index:03d}"
                        )

                        trips.append({
                            "id": trip_id,
                            "from": origin.getID(),
                            "to": destination.getID(),
                            "depart": departure,
                            "origin_area": origin_area,
                            "destination_area": destination_area,
                            "trip_type": (
                                "cross_area"
                                if is_cross_area
                                else "local"
                            )
                        })

                        if is_cross_area:
                            statistics[origin_area][
                                "accepted_cross_area"
                            ] += 1
                        else:
                            statistics[origin_area][
                                "accepted_local"
                            ] += 1

                        accepted = True
                        break

                if not accepted:

                    statistics[origin_area]["rejected"] += 1

                    rejected_pairs.append({
                        "origin_area": origin_area,
                        "destination_area": destination_area,
                        "hour": hour,
                        "trip_index": index,
                        "trip_type": (
                            "cross_area"
                            if is_cross_area
                            else "local"
                        ),
                        "reason": "No passenger path found after retries"
                    })

    # -------------------------------------
    # SORT BY DEPARTURE TIME
    # -------------------------------------

    trips.sort(key=lambda item: item["depart"])

    # -------------------------------------
    # CREATE SUMO TRIP FILE
    # -------------------------------------

    root = ET.Element("routes")

    ET.SubElement(
        root,
        "vType",
        id="car",
        vClass="passenger",
        length="5",
        maxSpeed="50"
    )

    for trip in trips:

        ET.SubElement(
            root,
            "trip",
            id=trip["id"],
            type="car",
            **{
                "from": trip["from"],
                "to": trip["to"],
                "depart": f"{trip['depart']:.2f}",
                "departLane": "best",
                "departSpeed": "max"
            }
        )

    tree = ET.ElementTree(root)

    ET.indent(tree, space="    ")

    tree.write(
        OUTPUT_FILE,
        encoding="utf-8",
        xml_declaration=True
    )

    # -------------------------------------
    # SAVE REJECTED PAIRS
    # -------------------------------------

    pd.DataFrame(rejected_pairs).to_csv(
        REJECTION_FILE,
        index=False
    )

    # -------------------------------------
    # DISPLAY SUMMARY
    # -------------------------------------

    print("\nAREA-WISE TRAFFIC SUMMARY")
    print("-------------------------")

    total_requested = 0
    total_accepted = 0
    total_local = 0
    total_cross = 0
    total_rejected = 0

    for area, stats in statistics.items():

        accepted = (
            stats["accepted_local"]
            + stats["accepted_cross_area"]
        )

        total_requested += stats["requested"]
        total_accepted += accepted
        total_local += stats["accepted_local"]
        total_cross += stats["accepted_cross_area"]
        total_rejected += stats["rejected"]

        print(f"\n{area}")
        print("Requested:", stats["requested"])
        print("Local trips:", stats["accepted_local"])
        print("Inter-area trips:", stats["accepted_cross_area"])
        print("Rejected:", stats["rejected"])

    print("\nFINAL TRAFFIC SUMMARY")
    print("---------------------")

    print("Requested trips:", total_requested)
    print("Accepted trips:", total_accepted)
    print("Local trips:", total_local)
    print("Inter-area trips:", total_cross)
    print("Rejected trips:", total_rejected)

    success_rate = (
        total_accepted / total_requested * 100
        if total_requested else 0
    )

    print("Generation success rate:", round(success_rate, 2), "%")
    print("Shortest-path checks cached:", len(path_cache))

    print("\nDemand type: Synthetic scenario assumptions")
    print("Simulation period: 24 hours")
    print("Vehicle class: passenger")

    print("\nTrip file:", OUTPUT_FILE)
    print("Rejected pairs:", REJECTION_FILE)

    print("\nTRAFFIC GENERATION COMPLETED")


if __name__ == "__main__":
    main()
