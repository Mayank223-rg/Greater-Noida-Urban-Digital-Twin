
import requests
import pandas as pd
from pathlib import Path


# -----------------------------------------
# PROJECT CONFIGURATION
# -----------------------------------------

ROOT = Path(__file__).resolve().parents[3]

REFERENCE_DATE = "2026-11-25"

OUTPUT_DIR = (
    ROOT
    / "backend/data/raw/real/weather"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = (
    OUTPUT_DIR / "greater_noida_weather_20261125.csv"
)


# -----------------------------------------
# STUDY AREA COORDINATES
# -----------------------------------------

LOCATIONS = [
    {
        "area_id": "A1",
        "area_name": "Knowledge Park III",
        "latitude": 28.472720,
        "longitude": 77.482000
    },
    {
        "area_id": "A2",
        "area_name": "Knowledge Park V",
        "latitude": 28.557054,
        "longitude": 77.453663
    },
    {
        "area_id": "A3",
        "area_name": "Pari Chowk",
        "latitude": 28.465258,
        "longitude": 77.510928
    },
    {
        "area_id": "A4",
        "area_name": "Surajpur",
        "latitude": 28.512038,
        "longitude": 77.481978
    }
]


# -----------------------------------------
# WEATHER VARIABLES
# -----------------------------------------

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
    "boundary_layer_height"
]


# -----------------------------------------
# API CONFIGURATION
# -----------------------------------------

API_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
)

params = {
    "latitude": ",".join(
        str(x["latitude"]) for x in LOCATIONS
    ),
    "longitude": ",".join(
        str(x["longitude"]) for x in LOCATIONS
    ),
    "start_date": REFERENCE_DATE,
    "end_date": REFERENCE_DATE,
    "hourly": ",".join(HOURLY_VARIABLES),
    "timezone": "Asia/Kolkata",
    "wind_speed_unit": "ms",
    "precipitation_unit": "mm"
}


# -----------------------------------------
# FETCH WEATHER DATA
# -----------------------------------------

print("\nGREATER NOIDA WEATHER DATA ACQUISITION")
print("--------------------------------------")

print("Reference date:", REFERENCE_DATE)
print("Study areas:", len(LOCATIONS))
print("Source: Open-Meteo Historical Weather API")

try:

    response = requests.get(
        API_URL,
        params=params,
        timeout=120
    )

    response.raise_for_status()

    result = response.json()

except requests.RequestException as error:

    raise SystemExit(
        f"\nWeather API request failed: {error}"
    )


# -----------------------------------------
# NORMALIZE API RESPONSE
# -----------------------------------------

if isinstance(result, dict):
    result = [result]

if len(result) != len(LOCATIONS):

    raise ValueError(
        "Unexpected number of location responses. "
        f"Expected {len(LOCATIONS)}, received {len(result)}"
    )


# -----------------------------------------
# BUILD WEATHER DATASET
# -----------------------------------------

frames = []

for location, weather in zip(LOCATIONS, result):

    hourly = weather.get("hourly")

    if not hourly or "time" not in hourly:

        raise ValueError(
            f"Hourly data missing for {location['area_name']}"
        )

    area_df = pd.DataFrame(hourly)

    area_df.insert(
        0,
        "area_name",
        location["area_name"]
    )

    area_df.insert(
        0,
        "area_id",
        location["area_id"]
    )

    area_df["latitude"] = weather.get(
        "latitude",
        location["latitude"]
    )

    area_df["longitude"] = weather.get(
        "longitude",
        location["longitude"]
    )

    area_df["data_source"] = (
        "OPEN_METEO_HISTORICAL_REANALYSIS"
    )

    frames.append(area_df)


# -----------------------------------------
# COMBINE ALL LOCATIONS
# -----------------------------------------

weather_df = pd.concat(
    frames,
    ignore_index=True
)

weather_df.rename(
    columns={"time": "timestamp"},
    inplace=True
)

weather_df["timestamp"] = pd.to_datetime(
    weather_df["timestamp"]
)


# -----------------------------------------
# SORT AND SAVE
# -----------------------------------------

weather_df.sort_values(
    ["area_name", "timestamp"],
    inplace=True
)

weather_df.reset_index(drop=True, inplace=True)

weather_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# -----------------------------------------
# DISPLAY RESULTS
# -----------------------------------------

print("\nWEATHER DATA SUMMARY")
print("--------------------")

print("Total records:", len(weather_df))

print(
    "Unique study areas:",
    weather_df["area_name"].nunique()
)

print(
    "Unique timestamps:",
    weather_df["timestamp"].nunique()
)

print("\nRecords by area:")

print(
    weather_df.groupby("area_name")
    .size()
    .to_string()
)

print("\nMissing values:")

print(
    weather_df.isnull()
    .sum()
    .to_string()
)

print("\nOutput file:")
print(OUTPUT_FILE)

print("\nWEATHER DATA ACQUISITION COMPLETED")
