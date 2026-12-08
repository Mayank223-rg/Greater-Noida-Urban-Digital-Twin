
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

def main():
    print("\nSTUDY AREA NETWORK COVERAGE")
    print("---------------------------")

    areas = pd.read_csv(AREAS_FILE)
    network = sumolib.net.readNet(str(NETWORK_FILE))

    for _, area in areas.iterrows():
        name = area["area_name"]
        lat = float(area["weather_latitude"])
        lon = float(area["weather_longitude"])

        x, y = network.convertLonLat2XY(lon, lat)

        edge = network.getNeighboringEdges(
            x, y, 1000
        )

        print(f"\nArea: {name}")
        print(f"Coordinates: {lat}, {lon}")
        print("Nearby road edges within 1 km:", len(edge))

        if edge:
            print("Coverage: FOUND")
        else:
            print("Coverage: NOT FOUND")

    print("\nCOVERAGE INSPECTION COMPLETED")

if __name__ == "__main__":
    main()
