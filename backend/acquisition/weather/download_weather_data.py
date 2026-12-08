
import requests
import pandas as pd
import time

from pathlib import Path


# -----------------------------------------
# 1. PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

STUDY_AREAS_FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "reference"
    / "study_areas.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "weather"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------
# 2. RESEARCH PERIOD
# -----------------------------------------

START_DATE = "2025-12-01"
END_DATE = "2026-11-30"

TIMEZONE = "Asia/Kolkata"

API_URL = "https://archive-api.open-meteo.com/v1/archive"


# -----------------------------------------
# 3. WEATHER VARIABLES
# -----------------------------------------

WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m"
]


# -----------------------------------------
# 4. LOAD STUDY AREAS
# -----------------------------------------

areas = pd.read_csv(STUDY_AREAS_FILE)

required_columns = [
    "area_id",
    "area_name",
    "weather_latitude",
    "weather_longitude"
]

if areas[required_columns].isnull().any().any():
    raise ValueError(
        "Study area coordinates are missing."
    )

all_weather_data = []


# -----------------------------------------
# 5. DOWNLOAD WEATHER
# -----------------------------------------

for _, area in areas.iterrows():

    area_id = area["area_id"]
    area_name = area["area_name"]

    latitude = area["weather_latitude"]
    longitude = area["weather_longitude"]

    print("\n--------------------------------")
    print("Area:", area_name)
    print("Latitude:", latitude)
    print("Longitude:", longitude)
    print("--------------------------------")

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "hourly": ",".join(WEATHER_VARIABLES),
        "timezone": TIMEZONE
    }

    try:

        response = requests.get(
            API_URL,
            params=params,
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        hourly = result.get("hourly")

        if not hourly:
            print("No hourly weather data returned.")
            continue

        weather_df = pd.DataFrame(hourly)

        weather_df.insert(0, "area_id", area_id)
        weather_df.insert(1, "area_name", area_name)

        weather_df["data_source"] = "Open-Meteo Historical API"
        weather_df["coordinate_latitude"] = latitude
        weather_df["coordinate_longitude"] = longitude

        all_weather_data.append(weather_df)

        print("Records downloaded:", len(weather_df))

        print(
            "Available variables:",
            list(weather_df.columns)
        )

    except requests.exceptions.RequestException as error:

        print("Download failed:", error)

    time.sleep(1)


# -----------------------------------------
# 6. COMBINE ALL AREAS
# -----------------------------------------

if not all_weather_data:

    raise RuntimeError(
        "No weather data was downloaded."
    )

combined_df = pd.concat(
    all_weather_data,
    ignore_index=True
)

combined_df["time"] = pd.to_datetime(
    combined_df["time"],
    errors="coerce"
)

combined_df = combined_df.sort_values(
    ["area_id", "time"]
)


# -----------------------------------------
# 7. SAVE DATASETS
# -----------------------------------------

combined_file = (
    OUTPUT_DIR
    / "greater_noida_weather_hourly.csv"
)

combined_df.to_csv(
    combined_file,
    index=False
)

print("\n================================")
print("WEATHER DOWNLOAD SUMMARY")
print("================================")

print("Total records:", len(combined_df))

print("\nRecords by area:")

print(
    combined_df.groupby("area_name").size()
)

print("\nDataset saved at:")
print(combined_file)

print("\nWEATHER DOWNLOAD COMPLETED")
