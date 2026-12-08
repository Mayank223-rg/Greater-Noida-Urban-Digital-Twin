
import os
import requests
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

ROOT = Path(__file__).resolve().parents[3]

REFERENCE_DATE = "2022-10-04"

API_URL = "https://api.openaq.org/v3"
API_KEY = os.getenv("OPENAQ_API_KEY", "").strip()

if not API_KEY:
    raise SystemExit("OpenAQ API key not configured.")

HEADERS = {
    "X-API-Key": API_KEY
}

OUTPUT_DIR = ROOT / "backend/data/raw/real/pollution"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = (
    OUTPUT_DIR /
    f"greater_noida_pollution_{REFERENCE_DATE.replace('-', '')}.csv"
)

# -----------------------------------------
# VERIFIED SENSOR IDs
# -----------------------------------------

SENSORS = [
    {
        "area_name": "Knowledge Park III",
        "location_id": 6978,
        "parameter": "pm25",
        "sensor_id": 20209
    },
    {
        "area_name": "Knowledge Park III",
        "location_id": 6978,
        "parameter": "pm10",
        "sensor_id": 20191
    },
    {
        "area_name": "Knowledge Park III",
        "location_id": 6978,
        "parameter": "no2",
        "sensor_id": 20177
    },
    {
        "area_name": "Knowledge Park III",
        "location_id": 6978,
        "parameter": "o3",
        "sensor_id": 20180
    },
    {
        "area_name": "Knowledge Park III",
        "location_id": 6978,
        "parameter": "co",
        "sensor_id": 20181
    },
    {
        "area_name": "Knowledge Park III",
        "location_id": 6978,
        "parameter": "so2",
        "sensor_id": 20227
    },
    {
        "area_name": "Knowledge Park V",
        "location_id": 6986,
        "parameter": "pm25",
        "sensor_id": 20242
    },
    {
        "area_name": "Knowledge Park V",
        "location_id": 6986,
        "parameter": "pm10",
        "sensor_id": 20241
    },
    {
        "area_name": "Knowledge Park V",
        "location_id": 6986,
        "parameter": "no2",
        "sensor_id": 20232
    },
    {
        "area_name": "Knowledge Park V",
        "location_id": 6986,
        "parameter": "o3",
        "sensor_id": 20237
    },
    {
        "area_name": "Knowledge Park V",
        "location_id": 6986,
        "parameter": "co",
        "sensor_id": 20230
    },
    {
        "area_name": "Knowledge Park V",
        "location_id": 6986,
        "parameter": "so2",
        "sensor_id": 20244
    }
]

# -----------------------------------------
# LOCAL DATE RANGE CONVERTED TO UTC
# -----------------------------------------

local_tz = ZoneInfo("Asia/Kolkata")
utc_tz = ZoneInfo("UTC")

start_local = datetime.fromisoformat(
    REFERENCE_DATE
).replace(tzinfo=local_tz)

end_local = start_local + timedelta(days=1)

date_from = (
    start_local.astimezone(utc_tz)
    .isoformat()
    .replace("+00:00", "Z")
)

date_to = (
    end_local.astimezone(utc_tz)
    .isoformat()
    .replace("+00:00", "Z")
)

# -----------------------------------------
# API SESSION
# -----------------------------------------

session = requests.Session()
session.headers.update(HEADERS)

# -----------------------------------------
# FETCH HOURLY POLLUTION DATA
# -----------------------------------------

all_records = []
sensor_summary = []

print("\nGREATER NOIDA POLLUTION DATA ACQUISITION")
print("----------------------------------------")
print("Reference date:", REFERENCE_DATE)
print("Monitoring stations: 2")
print("Pollutants: 6")
print("Sensors:", len(SENSORS))
print("UTC start:", date_from)
print("UTC end:", date_to)

for sensor in SENSORS:

    sensor_id = sensor["sensor_id"]

    print(
        f"\nFetching {sensor['parameter']} | "
        f"{sensor['area_name']} | Sensor {sensor_id}"
    )

    url = f"{API_URL}/sensors/{sensor_id}/hours"

    page = 1
    limit = 1000
    sensor_records = []
    failed = False

    while True:

        params = {
            "datetime_from": date_from,
            "datetime_to": date_to,
            "limit": limit,
            "page": page
        }

        try:

            response = session.get(
                url,
                params=params,
                timeout=60
            )

            response.raise_for_status()
            result = response.json()

        except requests.RequestException as error:

            print("Request failed:", error)
            failed = True
            break

        results = result.get("results", [])

        if not results:
            break

        for item in results:

            period = item.get("period") or {}

            start = period.get("datetimeFrom") or {}
            end = period.get("datetimeTo") or {}

            parameter_info = item.get("parameter") or {}

            all_records.append({
                "area_name": sensor["area_name"],
                "location_id": sensor["location_id"],
                "sensor_id": sensor_id,
                "parameter": sensor["parameter"],
                "value": item.get("value"),
                "unit": parameter_info.get("units"),
                "period_label": period.get("label"),
                "period_interval": period.get("interval"),
                "timestamp_start_local": start.get("local"),
                "timestamp_end_local": end.get("local"),
                "timestamp_start_utc": start.get("utc"),
                "timestamp_end_utc": end.get("utc"),
                "data_source": "OPENAQ_HOURLY_MEASUREMENTS"
            })

            sensor_records.append(item)

        if len(results) < limit:
            break

        page += 1

    print("Records retrieved:", len(sensor_records))

    sensor_summary.append({
        "area_name": sensor["area_name"],
        "parameter": sensor["parameter"],
        "sensor_id": sensor_id,
        "records_retrieved": len(sensor_records),
        "request_success": not failed
    })

# -----------------------------------------
# CHECK ACQUISITION RESULTS
# -----------------------------------------

summary_df = pd.DataFrame(sensor_summary)

print("\nSENSOR ACQUISITION SUMMARY")
print("--------------------------")
print(summary_df.to_string(index=False))

if not all_records:

    raise SystemExit(
        "\nNo pollution measurements were retrieved."
    )

if summary_df["records_retrieved"].eq(0).any():

    print(
        "\nWARNING: Some sensors returned zero records."
    )

# -----------------------------------------
# CREATE DATAFRAME
# -----------------------------------------

df = pd.DataFrame(all_records)

df["timestamp_start_local"] = pd.to_datetime(
    df["timestamp_start_local"]
)

df["timestamp_end_local"] = pd.to_datetime(
    df["timestamp_end_local"]
)

df["timestamp_start_utc"] = pd.to_datetime(
    df["timestamp_start_utc"],
    utc=True
)

df["timestamp_end_utc"] = pd.to_datetime(
    df["timestamp_end_utc"],
    utc=True
)

# -----------------------------------------
# DUPLICATE CHECK
# -----------------------------------------

duplicate_count = df.duplicated(
    subset=["sensor_id", "timestamp_start_utc"]
).sum()

print("\nDATA QUALITY CHECK")
print("------------------")
print("Total records:", len(df))
print("Duplicate sensor timestamps:", duplicate_count)

if duplicate_count > 0:

    print(
        "WARNING: Duplicate sensor timestamps detected."
    )

    df.drop_duplicates(
        subset=["sensor_id", "timestamp_start_utc"],
        keep="first",
        inplace=True
    )

# -----------------------------------------
# SORT AND SAVE
# -----------------------------------------

df.sort_values(
    ["area_name", "parameter", "timestamp_start_local"],
    inplace=True
)

df.to_csv(
    OUTPUT_FILE,
    index=False
)

# -----------------------------------------
# FINAL SUMMARY
# -----------------------------------------

print("\nPOLLUTION DATA SUMMARY")
print("----------------------")

print("Total records:", len(df))

print("\nRecords by station:")

print(
    df.groupby("area_name")
    .size()
    .to_string()
)

print("\nRecords by pollutant:")

print(
    df.groupby("parameter")
    .size()
    .to_string()
)

print("\nRecords by sensor:")

print(
    df.groupby(
        ["area_name", "parameter", "sensor_id"]
    ).size().to_string()
)

print("\nMissing values:")

print(
    df.isnull()
    .sum()
    .to_string()
)

print("\nOutput file:")
print(OUTPUT_FILE)

print("\nPOLLUTION DATA ACQUISITION COMPLETED")
