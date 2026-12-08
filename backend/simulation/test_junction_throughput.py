
import os
from collections import defaultdict

import traci

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

NET_FILE = os.path.join(
    PROJECT_ROOT,
    "backend", "data", "raw", "real",
    "roads", "extracted", "greater_noida.net.xml"
)

ROUTE_FILE = os.path.join(
    PROJECT_ROOT,
    "backend", "data", "raw", "synthetic",
    "traffic", "greater_noida_traffic.rou.xml"
)

JUNCTION_ID = "cluster_4223729219_9840476040"
SIMULATION_END = 86400


def main():
    command = [
        "sumo",
        "-n", NET_FILE,
        "-r", ROUTE_FILE,
        "--begin", "0",
        "--end", str(SIMULATION_END),
        "--step-length", "1",
        "--no-step-log", "true",
        "--time-to-teleport", "-1"
    ]

    pending = {}
    completed_crossings = defaultdict(int)
    incoming_crossings = defaultdict(int)
    movement_crossings = defaultdict(int)

    internal_to_movement = {}

    total_internal_entries = 0
    unconfirmed_exits = 0

    try:
        print("Starting SUMO throughput test...")
        traci.start(command)

        # Build the internal-lane to outgoing-edge mapping.
        controlled_links = (
            traci.trafficlight.getControlledLinks(JUNCTION_ID)
        )

        for connections in controlled_links:
            for incoming_lane, outgoing_lane, via_lane in connections:
                if via_lane:
                    incoming_edge = traci.lane.getEdgeID(incoming_lane)
                    outgoing_edge = traci.lane.getEdgeID(outgoing_lane)

                    internal_to_movement[via_lane] = (
                        incoming_edge,
                        outgoing_edge
                    )

        print("Internal lanes mapped:", len(internal_to_movement))

        while traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()

            # Detect vehicles entering the junction's internal lanes.
            for via_lane, movement in internal_to_movement.items():
                incoming_edge, outgoing_edge = movement

                vehicle_ids = traci.lane.getLastStepVehicleIDs(
                    via_lane
                )

                for vehicle_id in vehicle_ids:
                    if vehicle_id not in pending:
                        pending[vehicle_id] = (
                            incoming_edge,
                            outgoing_edge
                        )
                        total_internal_entries += 1

            # Confirm vehicles that have reached their mapped outgoing road.
            for vehicle_id, movement in list(pending.items()):
                incoming_edge, outgoing_edge = movement

                try:
                    current_road = traci.vehicle.getRoadID(vehicle_id)
                except traci.TraCIException:
                    continue

                if current_road == outgoing_edge:
                    completed_crossings[incoming_edge] += 1
                    movement_crossings[
                        (incoming_edge, outgoing_edge)
                    ] += 1

                    del pending[vehicle_id]

                elif not current_road.startswith(":"):
                    # Vehicle left the internal section without being
                    # observed on its expected outgoing edge.
                    del pending[vehicle_id]
                    unconfirmed_exits += 1

            current_time = traci.simulation.getTime()

            if int(current_time) % 3600 == 0:
                print(
                    f"Simulation time: {int(current_time) // 3600}/24 hours"
                )

        print("\n" + "=" * 65)
        print("JUNCTION THROUGHPUT RESULTS")
        print("=" * 65)

        print("Internal lane entries:", total_internal_entries)

        total_completed = sum(completed_crossings.values())
        print("Confirmed completed crossings:", total_completed)

        print("Unconfirmed exits:", unconfirmed_exits)
        print("Vehicles still pending:", len(pending))

        print("\nINCOMING ROAD-WISE CROSSINGS")

        for edge, count in sorted(completed_crossings.items()):
            print(f"{edge}: {count}")

        print("\nMOVEMENT-WISE CROSSINGS")

        for movement, count in sorted(movement_crossings.items()):
            incoming, outgoing = movement
            print(f"{incoming} -> {outgoing}: {count}")

        print("\nTHROUGHPUT TEST COMPLETED.")

    except Exception as error:
        print("\nERROR:", error)

    finally:
        if traci.isLoaded():
            traci.close()
            print("SUMO connection closed.")


if __name__ == "__main__":
    main()
