
import sys
import traci
from pathlib import Path

# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
)

ROUTE_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/synthetic/traffic/greater_noida_traffic.rou.xml"
)

JUNCTION_ID = "cluster_4223729219_9840476040"


# -----------------------------------------
# VALIDATE INPUTS
# -----------------------------------------

print("\nSUMO TRACI CONNECTION TEST")
print("--------------------------")

for file in [NETWORK_FILE, ROUTE_FILE]:
    if not file.exists():
        raise FileNotFoundError(file)

print("Network:", NETWORK_FILE.name)
print("Routes:", ROUTE_FILE.name)


# -----------------------------------------
# SUMO COMMAND
# -----------------------------------------

command = [
    "sumo",
    "--net-file", str(NETWORK_FILE),
    "--route-files", str(ROUTE_FILE),
    "--begin", "0",
    "--end", "86400",
    "--step-length", "1",
    "--no-step-log", "true"
]


# -----------------------------------------
# CONNECT TO SUMO
# -----------------------------------------

try:

    print("\nStarting SUMO through TraCI...")

    traci.start(command)

    print("TraCI connection established!")

    # -------------------------------------
    # CHECK SIMULATION
    # -------------------------------------

    print("\nSIMULATION INFORMATION")
    print("----------------------")

    print("Simulation time:", traci.simulation.getTime())

    # -------------------------------------
    # CHECK TRAFFIC LIGHTS
    # -------------------------------------

    traffic_lights = traci.trafficlight.getIDList()

    print("\nTraffic-light controllers:", len(traffic_lights))

    if JUNCTION_ID not in traffic_lights:
        raise RuntimeError("Selected junction not found!")

    # -------------------------------------
    # INSPECT SELECTED JUNCTION
    # -------------------------------------

    print("\nSELECTED RL JUNCTION")
    print("--------------------")

    print("Junction ID:", JUNCTION_ID)

    print(
        "Current program:",
        traci.trafficlight.getProgram(JUNCTION_ID)
    )

    print(
        "Current phase:",
        traci.trafficlight.getPhase(JUNCTION_ID)
    )

    print(
        "Phase duration:",
        traci.trafficlight.getPhaseDuration(JUNCTION_ID)
    )

    print(
        "Current signal state:",
        traci.trafficlight.getRedYellowGreenState(JUNCTION_ID)
    )

    # -------------------------------------
    # CONTROLLED CONNECTIONS
    # -------------------------------------

    controlled_links = (
        traci.trafficlight.getControlledLinks(JUNCTION_ID)
    )

    total_links = sum(len(group) for group in controlled_links)

    print("\nControlled signal indices:", len(controlled_links))
    print("Controlled connections:", total_links)

    print("\nTRACI TEST COMPLETED SUCCESSFULLY")

except Exception as error:

    print("\nTRACI TEST FAILED")
    print("-----------------")
    print(error)

    sys.exit(1)

finally:

    if traci.isLoaded():
        traci.close()

    print("\nSUMO connection closed.")
