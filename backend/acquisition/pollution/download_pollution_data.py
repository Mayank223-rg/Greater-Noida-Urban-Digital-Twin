
import os
import json
import time
import requests
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("OPENAQ_API_KEY")

if not API_KEY:
    raise ValueError("OpenAQ API key not found in .env")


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


# --------------------------------------------------
# 2. RESEARCH PERIOD
# --------------------------------------------------

# India is UTC+05:30.
# These UTC boundaries represent:
# 01 Dec 2025 00:00 IST
# 01 Dec 2026 00:00 IST (exclusive)

DATETIME_FROM = "2025-11-30T18:30:00Z"
DATETIME_TO = "2026-11-30T18:30:00Z"

LOCAL_TIMEZONE = "Asia/Kolkata"


# --------------------------------------------------
# 3. VERIFIED SENSOR LIST
# --------------------------------------------------

SENSORS = [
    # Knowledge Park III
    {
        "station": "Knowledge Park III",
        "location_id": 6978,
        "sensor_id": 12235191,
        "pollutant": "co"
    },
    {
        "station": "Knowledge Park III",
        "location_id": 6978,
        "sensor_id": 12235193,
        "pollutant": "no2"
    },
    {
        "station": "Knowledge Park III",
        "location_id": 6978,
        "sensor_id": 12235195,
        "pollutant": "pm10"
    },
    {
        "station": "Knowledge Park III",
        "location_id": 6978,
        "sensor_id": 12235196,
        "pollutant": "pm25"
    },
    {
        "station": "Knowledge Park III",
        "location_id": 6978,
        "sensor_id": 12235198,
        "pollutant": "so2"
    },

    # Knowledge Park V
    {
        "station": "Knowledge Park V",
        "location_id": 6986,
        "sensor_id": 12235930,
        "pollutant": "co"
    },
    {
        "station": "Knowledge Park V",
        "location_id": 6986,
        "sensor_id": 12235932,
        "pollutant": "no2"
    },
    {
        "station": "Knowledge Park V",
        "location_id": 6986,
        "sensor_id": 12235934,
        "pollutant": "pm10"
    },
    {
        "station": "Knowledge Park V",
        "location_id": 6986,
        "sensor_id": 12235935,
        "pollutant": "pm25"
    },
    {
        "station": "Knowledge Park V",
        "location_id": 6986,
        "sensor_id": 12235937,
        "pollutant": "so2"
    }
]


# --------------------------------------------------
# 4. API REQUEST SETTINGS
# --------------------------------------------------

headers = {
    "X-API-Key": API_KEY
}

all_records = []


# --------------------------------------------------
# 5. DOWNLOAD HOURLY DATA
# --------------------------------------------------

for sensor in SENSORS:

    sensor_id = sensor["sensor_id"]

    print("\n--------------------------------")
    print("Station:", sensor["station"])
    print("Pollutant:", sensor["pollutant"])
    print("Sensor ID:", sensor_id)
    print("--------------------------------")

    url = f"{BASE_URL}/{sensor_id}/hours"

    page = 1
    sensor_records = []

    while True:

        params = {
            "datetime_from": DATETIME_FROM,
            "datetime_to": DATETIME_TO,
            "limit": 1000,
            "page": page
        }

        try:
            response = requests.get(
                url,
                headers=headers,
                params=params,
                timeout=60
            )

            response.raise_for_status()

            data = response.json()

            results = data.get("results", [])

            if not results:
                break

            for item in results:

                period = item.get("period") or {}

                start = period.get("datetimeFrom") or {}
                end = period.get("datetimeTo") or {}

                coverage = item.get("coverage") or {}
                parameter = item.get("parameter") or {}

                record = {
                    "station": sensor["station"],
                    "location_id": sensor["location_id"],
                    "sensor_id": sensor_id,
                    "pollutant": sensor["pollutant"],
                    "parameter_name": parameter.get("name"),
                    "unit": parameter.get("units"),
                    "value": item.get("value"),
                    "period_start_utc": start.get("utc"),
                    "period_end_utc": end.get("utc"),
                    "observed_count": coverage.get("observedCount"),
                    "expected_count": coverage.get("expectedCount"),
                    "coverage_percent": coverage.get("percentComplete")
                }

                sensor_records.append(record)

            print(
                f"Page {page}: {len(results)} records downloaded"
            )

            meta = data.get("meta") or {}
            found = meta.get("found")

            if len(results) < 1000:
                break

            if isinstance(found, int):
                if page * 1000 >= found:
                    break

            page += 1
            time.sleep(0.2)

        except requests.exceptions.RequestException as error:

            print("Download failed:", error)
            break

    # Save original API response data for this sensor
    json_file = OUTPUT_DIR / f"sensor_{sensor_id}_hourly.json"

    with open(json_file, "w", encoding="utf-8") as file:
        json.dump(sensor_records, file, indent=4)

    all_records.extend(sensor_records)

    print("Total records for sensor:", len(sensor_records))


# --------------------------------------------------
# 6. CREATE COMBINED DATASET
# --------------------------------------------------

df = pd.DataFrame(all_records)

if df.empty:
    print("\nNo historical measurements were downloaded.")
    raise SystemExit(1)

df["period_end_utc"] = pd.to_datetime(
    df["period_end_utc"],
    utc=True,
    errors="coerce"
)

df["period_start_utc"] = pd.to_datetime(
    df["period_start_utc"],
    utc=True,
    errors="coerce"
)

df["period_end_local"] = (
    df["period_end_utc"]
    .dt.tz_convert(LOCAL_TIMEZONE)
)

df = df.sort_values(
    ["station", "pollutant", "period_end_utc"]
)


# --------------------------------------------------
# 7. SAVE COMBINED DATASET
# --------------------------------------------------

output_file = OUTPUT_DIR / "greater_noida_pollution_hourly.csv"

df.to_csv(output_file, index=False)


# --------------------------------------------------
# 8. DISPLAY DOWNLOAD SUMMARY
# --------------------------------------------------

print("\n================================")
print("POLLUTION DATA DOWNLOAD SUMMARY")
print("================================")

print("Total records:", len(df))

print("\nRecords by station and pollutant:")

print(
    df.groupby(
        ["station", "pollutant"]
    ).size().to_string()
)

print("\nCombined dataset saved at:")
print(output_file)

print("\nDOWNLOAD PROCESS COMPLETED")
