
import csv
import xml.etree.ElementTree as ET
from pathlib import Path


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_DIR = PROJECT_ROOT / "backend/data/processed/simulation"

OUTPUT_DIR = (
    PROJECT_ROOT / "backend/data/processed/traffic_features"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE_FILE = INPUT_DIR / "edge_data.xml"
TRIP_FILE = INPUT_DIR / "tripinfo.xml"

EDGE_OUTPUT = OUTPUT_DIR / "traffic_edge_features.csv"
TRIP_OUTPUT = OUTPUT_DIR / "traffic_trip_features.csv"

BATCH_SIZE = 5000


# -----------------------------------------
# STREAM EDGE DATA IN BATCHES
# -----------------------------------------


def extract_edge_data():

    if not EDGE_FILE.exists():
        raise FileNotFoundError(EDGE_FILE)

    print("\nEXTRACTING EDGE DATA")
    print("--------------------")

    total_records = 0
    batch = []

    # Fixed schema supports different SUMO edge attributes
    fieldnames = [
        "interval_begin",
        "interval_end",
        "id",
        "sampledSeconds",
        "density",
        "laneDensity",
        "occupancy",
        "waitingTime",
        "timeLoss",
        "speed",
        "speedRelative",
        "flow",
        "departed",
        "arrived",
        "entered",
        "left",
        "laneChangedFrom",
        "laneChangedTo",
        "traveltime",
        "overlapTraveltime",
        "overlapSpeed",
        "overlapDensity",
        "jamLengthInMeters",
        "maxJamLengthInMeters",
        "meanMaxJamLengthInMeters",
        "vehicleSum"
    ]

    with open(
        EDGE_OUTPUT,
        "w",
        newline="",
        encoding="utf-8"
    ) as output:

        writer = csv.DictWriter(
            output,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )

        writer.writeheader()

        root = None

        for event, element in ET.iterparse(
            EDGE_FILE,
            events=("start", "end")
        ):

            if event == "start" and root is None:
                root = element

            if event == "end" and element.tag == "interval":

                interval_begin = element.get("begin", "")
                interval_end = element.get("end", "")

                for child in element:

                    if child.tag != "edge":
                        continue

                    record = child.attrib.copy()

                    record["interval_begin"] = interval_begin
                    record["interval_end"] = interval_end

                    batch.append(record)

                    if len(batch) >= BATCH_SIZE:

                        writer.writerows(batch)

                        total_records += len(batch)
                        batch.clear()

                        print(
                            f"Records written: {total_records:,}"
                        )

                if batch:

                    writer.writerows(batch)

                    total_records += len(batch)
                    batch.clear()

                element.clear()

                if root is not None:
                    root.clear()

    print("\nEDGE EXTRACTION COMPLETED")
    print("Total records:", f"{total_records:,}")
    print("Output:", EDGE_OUTPUT)

    return total_records


# -----------------------------------------
# STREAM TRIP DATA
# -----------------------------------------

def extract_trip_data():

    if not TRIP_FILE.exists():
        raise FileNotFoundError(TRIP_FILE)

    print("\nEXTRACTING TRIP DATA")
    print("--------------------")

    total_records = 0
    batch = []
    fieldnames = None

    with open(
        TRIP_OUTPUT,
        "w",
        newline="",
        encoding="utf-8"
    ) as output:

        writer = None

        for event, element in ET.iterparse(
            TRIP_FILE,
            events=("end",)
        ):

            if element.tag == "tripinfo":

                record = element.attrib.copy()

                if fieldnames is None:

                    fieldnames = list(record.keys())

                    writer = csv.DictWriter(
                        output,
                        fieldnames=fieldnames
                    )

                    writer.writeheader()

                batch.append(record)

                if len(batch) >= BATCH_SIZE:

                    writer.writerows(batch)

                    total_records += len(batch)
                    batch.clear()

                element.clear()

        if batch:

            writer.writerows(batch)
            total_records += len(batch)
            batch.clear()

    print("\nTRIP EXTRACTION COMPLETED")
    print("Total records:", f"{total_records:,}")
    print("Output:", TRIP_OUTPUT)

    return total_records


# -----------------------------------------
# MAIN
# -----------------------------------------

if __name__ == "__main__":

    print("\nMEMORY-EFFICIENT TRAFFIC EXTRACTION")
    print("-----------------------------------")

    edge_count = extract_edge_data()
    trip_count = extract_trip_data()

    print("\nEXTRACTION SUMMARY")
    print("------------------")
    print("Edge records:", f"{edge_count:,}")
    print("Trip records:", f"{trip_count:,}")

    print("\nTRAFFIC FEATURE EXTRACTION COMPLETED")
