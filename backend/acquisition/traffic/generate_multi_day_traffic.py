
import os
import sys
import random
import argparse
import xml.etree.ElementTree as ET

from pathlib import Path

import pandas as pd


# =====================================================
# PROJECT CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

ROAD_DATA = (
    PROJECT_ROOT
    / "backend/data/processed/study_area_roads.csv"
)

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
)

OUTPUT_ROOT = (
    PROJECT_ROOT
    / "backend/data/raw/synthetic/traffic/multi_day"
)

BASE_TRIPS_PER_HOUR = 20

LOCAL_TRIP_RATIO = 0.70
CROSS_AREA_TRIP_RATIO = 0.30

MAX_ATTEMPTS_PER_TRIP = 15


# =====================================================
# DAILY DEMAND PROFILES
# =====================================================

def demand_multiplier(hour, day_type):

    if day_type == "weekday":

        if 7 <= hour <= 9:
            return 1.5

        if 17 <= hour <= 20:
            return 1.6

        if 10 <= hour <= 16:
            return 1.0

        if 21 <= hour <= 22:
            return 0.6

        return 0.3

    else:

        if 8 <= hour <= 11:
            return 1.1

        if 12 <= hour <= 16:
            return 1.2

        if 17 <= hour <= 21:
            return 1.4

        if 22 <= hour <= 23:
            return 0.7

        return 0.25


# =====================================================
# SHORTEST PATH VALIDATION
# =====================================================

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


# =====================================================
# MAIN GENERATOR
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--day", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)

    parser.add_argument(
        "--day-type",
        choices=["weekday", "weekend"],
        required=True
    )

    parser.add_argument(
        "--demand-scale",
        type=float,
        default=1.0
    )

    args = parser.parse_args()

    if args.day < 1:
        raise ValueError("Day number must be positive.")

    if args.demand_scale <= 0:
        raise ValueError("Demand scale must be greater than zero.")

    random.seed(args.seed)

    day_folder = OUTPUT_ROOT / f"day_{args.day:03d}"
    day_folder.mkdir(parents=True, exist_ok=True)

    OUTPUT_FILE = day_folder / "traffic.trips.xml"
    REJECTION_FILE = day_folder / "rejected_pairs.csv"

    print("\nGREATER NOIDA MULTI-DAY TRAFFIC GENERATOR")
    print("----------------------------------------")

    print("Simulation day:", args.day)
    print("Random seed:", args.seed)
    print("Day type:", args.day_type)
    print("Demand scale:", args.demand_scale)

    if not ROAD_DATA.exists():
        raise FileNotFoundError(ROAD_DATA)

    if not NETWORK_FILE.exists():
        raise FileNotFoundError(NETWORK_FILE)

    roads = pd.read_csv(ROAD_DATA)

    print("\nLoading SUMO network...")

    sumo_home = os.environ.get("SUMO_HOME")

    if not sumo_home:
        raise EnvironmentError(
            "SUMO_HOME is not configured."
        )

    sys.path.append(str(Path(sumo_home) / "tools"))

    import sumolib

    network = sumolib.net.readNet(str(NETWORK_FILE))

    network_edges = {
        edge.getID(): edge
        for edge in network.getEdges()
        if edge.allows("passenger")
        and edge.getFunction() != "internal"
    }

    # ---------------------------------------------
    # BUILD AREA EDGE LISTS
    # ---------------------------------------------

    area_edges = {}

    area_codes = {
        "Knowledge Park III": "A1",
        "Knowledge Park V": "A2",
        "Pari Chowk": "A3",
        "Surajpur": "A4"
    }

    for area_name, group in roads.groupby("area_name"):

        edge_ids = (
            group["road_edge_id"]
            .astype(str)
            .unique()
        )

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

    # ---------------------------------------------
    # GENERATE TRIPS
    # ---------------------------------------------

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
                BASE_TRIPS_PER_HOUR
                * demand_multiplier(hour, args.day_type)
                * args.demand_scale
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
                            f"D{args.day:03d}_"
                            f"{area_code}_{hour:02d}_{index:03d}"
                        )

                        trips.append({
                            "id": trip_id,
                            "from": origin.getID(),
                            "to": destination.getID(),
                            "depart": departure,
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
                        "reason": "No passenger path found"
                    })

    # ---------------------------------------------
    # SORT TRIPS
    # ---------------------------------------------

    trips.sort(key=lambda item: item["depart"])

    # ---------------------------------------------
    # CREATE TRIP XML
    # ---------------------------------------------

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

    # ---------------------------------------------
    # SAVE REJECTED TRIPS
    # ---------------------------------------------

    pd.DataFrame(rejected_pairs).to_csv(
        REJECTION_FILE,
        index=False
    )

    # ---------------------------------------------
    # SUMMARY
    # ---------------------------------------------

    total_requested = 0
    total_accepted = 0

    print("\nAREA-WISE SUMMARY")
    print("-----------------")

    for area, stats in statistics.items():

        accepted = (
            stats["accepted_local"]
            + stats["accepted_cross_area"]
        )

        total_requested += stats["requested"]
        total_accepted += accepted

        print(f"\n{area}")
        print("Requested:", stats["requested"])
        print("Local:", stats["accepted_local"])
        print("Cross-area:", stats["accepted_cross_area"])
        print("Rejected:", stats["rejected"])

    success_rate = (
        total_accepted / total_requested * 100
        if total_requested else 0
    )

    print("\nFINAL SUMMARY")
    print("-------------")
    print("Requested trips:", total_requested)
    print("Accepted trips:", total_accepted)
    print("Rejected trips:", len(rejected_pairs))
    print("Success rate:", round(success_rate, 2), "%")
    print("Shortest-path cache:", len(path_cache))

    print("\nTrip file:", OUTPUT_FILE)
    print("Rejection file:", REJECTION_FILE)

    print("\nMULTI-DAY TRAFFIC GENERATION COMPLETED")


if __name__ == "__main__":
    main()
