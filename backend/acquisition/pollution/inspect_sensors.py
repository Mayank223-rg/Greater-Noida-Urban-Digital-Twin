
import os
import requests
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("OPENAQ_API_KEY")

if not API_KEY:
    raise ValueError("OpenAQ API key not found.")

BASE_URL = "https://api.openaq.org/v3/sensors"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "pollution"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Selected sensors from Knowledge Park III and V

SENSORS = [
    # Knowledge Park III
    {"station": "Knowledge Park III", "id": 12235192},  # CO
    {"station": "Knowledge Park III", "id": 12235193},  # NO2
    {"station": "Knowledge Park III", "id": 12235195},  # PM10
    {"station": "Knowledge Park III", "id": 12235196},  # PM2.5
    {"station": "Knowledge Park III", "id": 12235198},  # SO2

    # Knowledge Park V
    {"station": "Knowledge Park V", "id": 12235930},  # CO
    {"station": "Knowledge Park V", "id": 12235932},  # NO2
    {"station": "Knowledge Park V", "id": 12235934},  # PM10
    {"station": "Knowledge Park V", "id": 12235935},  # PM2.5
    {"station": "Knowledge Park V", "id": 12235937},  # SO2
]


headers = {
    "X-API-Key": API_KEY
}

records = []

print("INSPECTING OPENAQ SENSOR COVERAGE")
print("---------------------------------")


for item in SENSORS:

    sensor_id = item["id"]

    print(f"Checking sensor: {sensor_id}")

    url = f"{BASE_URL}/{sensor_id}"

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()

        result = response.json().get("results", [])

        if not result:
            print("No sensor details found.")
            continue

        sensor = result[0]

        parameter = sensor.get("parameter") or {}

        first = sensor.get("datetimeFirst") or {}
        last = sensor.get("datetimeLast") or {}
        coverage = sensor.get("coverage") or {}

        records.append({
            "station": item["station"],
            "sensor_id": sensor_id,
            "sensor_name": sensor.get("name"),
            "parameter": parameter.get("name"),
            "units": parameter.get("units"),
            "first_reading_utc": first.get("utc"),
            "last_reading_utc": last.get("utc"),
            "coverage": str(coverage)
        })

    except requests.exceptions.RequestException as error:
        print(f"Error for sensor {sensor_id}: {error}")


# Save results
df = pd.DataFrame(records)

output_file = OUTPUT_DIR / "sensor_coverage_report.csv"

df.to_csv(output_file, index=False)

print("\nSENSOR COVERAGE REPORT")
print("----------------------")

if not df.empty:
    print(
        df[
            [
                "station",
                "sensor_id",
                "parameter",
                "units",
                "first_reading_utc",
                "last_reading_utc"
            ]
        ].to_string(index=False)
    )

print("\nReport saved at:")
print(output_file)
