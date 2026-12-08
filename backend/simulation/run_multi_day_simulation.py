
import subprocess
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET


PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
)

OUTPUT_ROOT = (
    PROJECT_ROOT
    / "backend/data/processed/simulation/multi_day"
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--day", type=int, required=True)

    args = parser.parse_args()

    day_folder = (
        PROJECT_ROOT
        / "backend/data/raw/synthetic/traffic/multi_day"
        / f"day_{args.day:03d}"
    )

    route_file = day_folder / "traffic.rou.xml"

    if not NETWORK_FILE.exists():
        raise FileNotFoundError(NETWORK_FILE)

    if not route_file.exists():
        raise FileNotFoundError(route_file)

    simulation_folder = (
        OUTPUT_ROOT / f"day_{args.day:03d}"
    )

    simulation_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    edge_file = simulation_folder / "edge_data.xml"
    trip_file = simulation_folder / "tripinfo.xml"
    summary_file = simulation_folder / "simulation_summary.xml"
    queue_file = simulation_folder / "queue_data.xml"
    additional_file = simulation_folder / "simulation.add.xml"

    # -----------------------------------------
    # CREATE EDGE DATA CONFIGURATION
    # -----------------------------------------

    root = ET.Element("additional")

    ET.SubElement(
        root,
        "edgeData",
        id=f"greater_noida_day_{args.day:03d}",
        file=str(edge_file),
        period="300",
        excludeEmpty="false",
        withInternal="false"
    )

    tree = ET.ElementTree(root)

    ET.indent(tree, space="    ")

    tree.write(
        additional_file,
        encoding="utf-8",
        xml_declaration=True
    )

    # -----------------------------------------
    # RUN SUMO
    # -----------------------------------------

    command = [
        "sumo",
        "--net-file", str(NETWORK_FILE),
        "--route-files", str(route_file),
        "--additional-files", str(additional_file),
        "--begin", "0",
        "--end", "86400",
        "--step-length", "1",
        "--tripinfo-output", str(trip_file),
        "--summary-output", str(summary_file),
        "--queue-output", str(queue_file),
        "--no-step-log", "true",
        "--duration-log.statistics", "true"
    ]

    print("\nGREATER NOIDA MULTI-DAY SIMULATION")
    print("----------------------------------")
    print("Day:", args.day)
    print("Route file:", route_file)
    print("Simulation duration: 24 hours")
    print("Output interval: 5 minutes")

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.stdout:
        print("\nSUMO OUTPUT:")
        print(result.stdout[-3000:])

    if result.stderr:
        print("\nSUMO MESSAGES:")
        print(result.stderr[-3000:])

    if result.returncode != 0:
        raise RuntimeError(
            f"SUMO simulation failed: {result.returncode}"
        )

    if not edge_file.exists():
        raise FileNotFoundError(edge_file)

    print("\nSIMULATION COMPLETED")
    print("--------------------")

    for file in [
        edge_file,
        trip_file,
        summary_file,
        queue_file
    ]:

        if file.exists():

            print(
                file.name,
                f"{file.stat().st_size / (1024 * 1024):.2f} MB"
            )

    print("\nOutput directory:", simulation_folder)


if __name__ == "__main__":
    main()
