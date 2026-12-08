
import pandas as pd
import sumolib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

NETWORK_FILE = (
    PROJECT_ROOT / "backend" / "data" / "raw" / "real"
    / "roads" / "extracted" / "greater_noida.net.xml"
)

AREAS_FILE = (
    PROJECT_ROOT / "backend" / "data" / "reference"
    / "study_areas.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "backend" / "data" / "processed"
    / "study_area_roads.csv"
)

SEARCH_RADIUS_METERS = 1000


def main():
    print("\nEXTRACTING STUDY AREA ROAD NETWORKS")
    print("-----------------------------------")

    areas = pd.read_csv(AREAS_FILE)
    network = sumolib.net.readNet(str(NETWORK_FILE))

    records = []

    for _, area in areas.iterrows():
        area_id = area["area_id"]
        area_name = area["area_name"]

        lat = float(area["weather_latitude"])
        lon = float(area["weather_longitude"])

        x, y = network.convertLonLat2XY(lon, lat)

        nearby_edges = network.getNeighboringEdges(
            x, y, SEARCH_RADIUS_METERS
        )

        print(f"\n{area_name}: {len(nearby_edges)} nearby edges")

        for edge, distance in nearby_edges:
            if edge.getFunction() == "internal":
                continue

            lanes = edge.getLanes()

            records.append({
                "area_id": area_id,
                "area_name": area_name,
                "road_edge_id": edge.getID(),
                "distance_from_area_m": round(distance, 2),
                "road_length_m": edge.getLength(),
                "speed_limit_mps": edge.getSpeed(),
                "lane_count": len(lanes),
                "from_junction": edge.getFromNode().getID(),
                "to_junction": edge.getToNode().getID()
            })

    df = pd.DataFrame(records)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print("\nEXTRACTION SUMMARY")
    print("------------------")
    print("Total road records:", len(df))
    print("\nRecords by area:")
    print(df.groupby("area_name")["road_edge_id"].count())

    print("\nSaved:", OUTPUT_FILE)
    print("\nROAD EXTRACTION COMPLETED")


if __name__ == "__main__":
    main()
