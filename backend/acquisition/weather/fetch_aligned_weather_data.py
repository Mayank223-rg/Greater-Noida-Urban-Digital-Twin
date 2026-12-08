
import requests
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIR = ROOT / "backend/data/raw/real/weather"
OUTPUT_FILE = OUTPUT_DIR / "greater_noida_weather_20221004.csv"

API_URL = "https://archive-api.open-meteo.com/v1/archive"

REFERENCE_DATE = "2022-10-04"

STUDY_AREAS = {
    "Knowledge Park III": {
        "latitude": 28.4745,
        "longitude": 77.4895
    },
    "Knowledge Park V": {
        "latitude": 28.4660,
        "longitude": 77.5050
    },
    "Pari Chowk": {
        "latitude": 28.4652,
        "longitude": 77.5080
    },
    "Surajpur": {
        "latitude": 28.5160,
        "longitude": 77.5080
    }
}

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


def fetch_weather(area_name, coordinates):

    params = {
        "latitude": coordinates["latitude"],
        "longitude": coordinates["longitude"],
        "start_date": REFERENCE_DATE,
        "end_date": REFERENCE_DATE,
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": "Asia/Kolkata"
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    hourly_df = pd.DataFrame(data["hourly"])

    hourly_df["area_name"] = area_name
    hourly_df["latitude"] = coordinates["latitude"]
    hourly_df["longitude"] = coordinates["longitude"]
    hourly_df["data_source"] = "Open-Meteo Historical API"

    return hourly_df


def main():

    print("\nFETCHING ALIGNED HISTORICAL WEATHER DATA")
    print("=" * 65)

    print("Reference date:", REFERENCE_DATE)

    all_data = []

    for area_name, coordinates in STUDY_AREAS.items():

        print("\nFetching:", area_name)

        try:
            area_df = fetch_weather(
                area_name,
                coordinates
            )

            print("Records fetched:", len(area_df))

            all_data.append(area_df)

        except Exception as error:
            print("ERROR:", area_name, error)
            raise

    final_df = pd.concat(
        all_data,
        ignore_index=True
    )

    final_df["time"] = pd.to_datetime(final_df["time"])

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    final_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nWEATHER DATASET SUMMARY")
    print("-" * 65)

    print("Total records:", len(final_df))
    print("Study areas:", final_df["area_name"].nunique())
    print("Unique timestamps:", final_df["time"].nunique())
    print("Total columns:", len(final_df.columns))

    print("\nMISSING VALUES")
    print(final_df.isnull().sum().to_string())

    print("\nRECORDS PER AREA")
    print(final_df.groupby("area_name").size().to_string())

    print("\nOUTPUT FILE:")
    print(OUTPUT_FILE)

    print("\nWEATHER ACQUISITION COMPLETED")


if __name__ == "__main__":
    main()
