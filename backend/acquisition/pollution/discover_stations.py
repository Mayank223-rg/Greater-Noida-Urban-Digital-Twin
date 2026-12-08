
import os
import requests
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv


# -------------------------------------------------
# 1. PROJECT PATHS AND API CONFIGURATION
# -------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("OPENAQ_API_KEY")

if not API_KEY:
    raise ValueError("OpenAQ API key not found in .env file")


BASE_URL = "https://api.openaq.org/v3/locations"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "pollution"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -------------------------------------------------
# 2. GREATER NOIDA SEARCH AREA
# -------------------------------------------------

# Bounding box:
# Minimum longitude, minimum latitude,
# Maximum longitude, maximum latitude

SEARCH_AREA = "77.3500,28.4000,77.6000,28.6200"


# -------------------------------------------------
# 3. REQUEST MONITORING STATIONS
# -------------------------------------------------

headers = {
    "X-API-Key": API_KEY
}

params = {
    "bbox": SEARCH_AREA,
    "iso": "IN",
    "limit": 1000,
    "page": 1
}


print("Searching OpenAQ for monitoring stations...")
print("Study region: Greater Noida")
print("Please wait...\n")


response = requests.get(
    BASE_URL,
    headers=headers,
    params=params,
    timeout=60
)

if response.status_code != 200:
    print("API request failed.")
    print("Status code:", response.status_code)
    print("Response:", response.text[:500])
    raise SystemExit(1)


data = response.json()

locations = data.get("results", [])


# -------------------------------------------------
# 4. SAVE ORIGINAL API RESPONSE
# -------------------------------------------------

json_file = OUTPUT_DIR / "openaq_locations_greater_noida.json"

with open(json_file, "w", encoding="utf-8") as file:
    import json
    json.dump(data, file, indent=4, ensure_ascii=False)


# -------------------------------------------------
# 5. EXTRACT STATION AND SENSOR INFORMATION
# -------------------------------------------------

station_rows = []
sensor_rows = []

for location in locations:

    coordinates = location.get("coordinates") or {}

    latitude = coordinates.get("latitude")
    longitude = coordinates.get("longitude")

    station = {
        "location_id": location.get("id"),
        "location_name": location.get("name"),
        "latitude": latitude,
        "longitude": longitude,
        "is_monitor": location.get("isMonitor"),
        "is_mobile": location.get("isMobile"),
        "first_reading": (
            location.get("datetimeFirst") or {}
        ).get("utc"),
        "last_reading": (
            location.get("datetimeLast") or {}
        ).get("utc")
    }

    station_rows.append(station)

    sensors = location.get("sensors", [])

    for sensor in sensors:

        parameter = sensor.get("parameter") or {}

        sensor_rows.append({
            "location_id": location.get("id"),
            "location_name": location.get("name"),
            "sensor_id": sensor.get("id"),
            "sensor_name": sensor.get("name"),
            "parameter_id": parameter.get("id"),
            "parameter_name": parameter.get("name"),
            "parameter_units": parameter.get("units"),
            "latitude": latitude,
            "longitude": longitude
        })


# -------------------------------------------------
# 6. SAVE STATION AND SENSOR CSV FILES
# -------------------------------------------------

stations_df = pd.DataFrame(station_rows)
sensors_df = pd.DataFrame(sensor_rows)

stations_file = OUTPUT_DIR / "monitoring_stations.csv"
sensors_file = OUTPUT_DIR / "monitoring_sensors.csv"

stations_df.to_csv(stations_file, index=False)
sensors_df.to_csv(sensors_file, index=False)


# -------------------------------------------------
# 7. DISPLAY RESULTS
# -------------------------------------------------

print("DISCOVERY COMPLETED")
print("-------------------")

print("Total stations found:", len(stations_df))
print("Total sensors found:", len(sensors_df))

if not stations_df.empty:

    print("\nMONITORING STATIONS:")

    print(
        stations_df[
            ["location_id", "location_name", "is_monitor"]
        ].to_string(index=False)
    )

if not sensors_df.empty:

    print("\nAVAILABLE POLLUTANTS / PARAMETERS:")

    print(
        sensors_df[
            ["location_name", "sensor_id", "parameter_name", "parameter_units"]
        ].to_string(index=False)
    )

print("\nFILES SAVED:")
print(stations_file)
print(sensors_file)
print(json_file)
