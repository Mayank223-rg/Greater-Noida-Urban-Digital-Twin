
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "roads"
    / "extracted"
    / "greater_noida.net.xml"
)


def main():
    print("\nGREATER NOIDA NETWORK VALIDATION")
    print("--------------------------------")

    if not NETWORK_FILE.exists():
        print("ERROR: Network file not found:", NETWORK_FILE)
        return

    print("Reading network file...")

    root = ET.parse(NETWORK_FILE).getroot()

    edges = root.findall("edge")
    junctions = root.findall("junction")
    connections = root.findall("connection")
    traffic_lights = root.findall("tlLogic")

    usable_edges = [
        edge for edge in edges
        if edge.get("function") != "internal"
    ]

    print("Network file:", NETWORK_FILE.name)
    print("Total edges:", len(edges))
    print("Usable road edges:", len(usable_edges))
    print("Junctions:", len(junctions))
    print("Connections:", len(connections))
    print("Traffic light systems:", len(traffic_lights))

    lengths = []

    for edge in usable_edges:
        edge_length = edge.get("length")

        if edge_length is not None:
            lengths.append(float(edge_length))
        else:
            lanes = edge.findall("lane")

            if lanes:
                lane_length = lanes[0].get("length")

                if lane_length is not None:
                    lengths.append(float(lane_length))

    print("\nROAD LENGTH SUMMARY")

    if lengths:
        print("Edges with length data:", len(lengths))
        print("Total road length (km):", round(sum(lengths) / 1000, 2))
        print("Average edge length (m):", round(sum(lengths) / len(lengths), 2))
    else:
        print("WARNING: No road-length data found.")

    print("\nNETWORK VALIDATION INSPECTION COMPLETED")


if __name__ == "__main__":
    main()
