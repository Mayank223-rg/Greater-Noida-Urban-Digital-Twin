
import traci
import os

# Project configuration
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

def main():
    command = [
        "sumo",
        "-n", NET_FILE,
        "-r", ROUTE_FILE,
        "--begin", "0",
        "--end", "86400",
        "--step-length", "1",
        "--no-step-log", "true",
        "--time-to-teleport", "-1"
    ]

    try:
        print("Starting SUMO...")
        traci.start(command)

        print("\nSELECTED JUNCTION:", JUNCTION_ID)

        controlled_links = (
            traci.trafficlight.getControlledLinks(JUNCTION_ID)
        )

        print("\nTOTAL SIGNAL INDICES:", len(controlled_links))

        print("\nJUNCTION CONNECTION DETAILS")
        print("=" * 75)

        for signal_index, connections in enumerate(controlled_links):

            print(f"\nSignal Index: {signal_index}")

            if not connections:
                print("  No connection assigned")
                continue

            for connection_number, link in enumerate(connections):

                incoming_lane, outgoing_lane, via_lane = link

                incoming_edge = traci.lane.getEdgeID(incoming_lane)
                outgoing_edge = traci.lane.getEdgeID(outgoing_lane)

                print(f"  Connection {connection_number + 1}")
                print(f"    Incoming lane : {incoming_lane}")
                print(f"    Incoming edge : {incoming_edge}")
                print(f"    Outgoing lane : {outgoing_lane}")
                print(f"    Outgoing edge : {outgoing_edge}")
                print(f"    Internal lane : {via_lane}")

        print("\nINSPECTION COMPLETED SUCCESSFULLY.")

    except Exception as error:
        print("\nERROR:", error)

    finally:
        if traci.isLoaded():
            traci.close()
            print("\nSUMO connection closed.")

if __name__ == "__main__":
    main()
