
import pandas as pd
from pathlib import Path


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "reference"
    / "traffic_templates"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------
# TRAFFIC OBSERVATION COLUMNS
# -----------------------------------------

columns = [
    "observation_id",
    "area_id",
    "area_name",
    "observation_site",
    "observation_date",
    "start_time",
    "end_time",
    "approach_direction",

    "two_wheelers",
    "cars",
    "auto_rickshaws",
    "buses",
    "light_commercial_vehicles",
    "heavy_commercial_vehicles",

    "total_vehicles",
    "queue_length_vehicles",
    "congestion_level",

    "weather_condition",
    "road_condition",
    "observer_id",

    "video_filename",
    "manual_count_verified",
    "remarks"
]


# -----------------------------------------
# CREATE EMPTY DATASET
# -----------------------------------------

df = pd.DataFrame(columns=columns)

output_file = OUTPUT_DIR / "manual_traffic_observations.csv"

df.to_csv(output_file, index=False)


# -----------------------------------------
# CREATE FIELD LOCATION REFERENCE
# -----------------------------------------

locations = [
    {
        "area_id": "A1",
        "area_name": "Knowledge Park III",
        "observation_site": "LG Gol Chakkar"
    },
    {
        "area_id": "A2",
        "area_name": "Knowledge Park V",
        "observation_site": "Ch Shri Rajesh Pilot Gol Chakkar"
    },
    {
        "area_id": "A3",
        "area_name": "Pari Chowk",
        "observation_site": "Main Pari Chowk Junction"
    },
    {
        "area_id": "A4",
        "area_name": "Surajpur",
        "observation_site": "Surajpur Golchakkar"
    }
]

location_file = OUTPUT_DIR / "traffic_observation_locations.csv"

pd.DataFrame(locations).to_csv(
    location_file,
    index=False
)


# -----------------------------------------
# DISPLAY RESULTS
# -----------------------------------------

print("TRAFFIC DATA COLLECTION TEMPLATE CREATED")
print("-----------------------------------------")

print("Observation dataset:")
print(output_file)

print("\nLocation reference:")
print(location_file)

print("\nNumber of study locations:", len(locations))

print("\nTotal columns:", len(columns))

print("\nReady for field observations!")
