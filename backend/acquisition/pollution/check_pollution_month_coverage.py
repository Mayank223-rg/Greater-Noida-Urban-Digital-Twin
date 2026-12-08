
import os
import requests
import pandas as pd
from pathlib import Path

API_URL = "https://api.openaq.org/v3"
API_KEY = os.getenv("OPENAQ_API_KEY", "").strip()

if not API_KEY:
    raise SystemExit("OPENAQ_API_KEY is not configured.")

HEADERS = {"X-API-Key": API_KEY}

START_DATE = "2022-10-01"
END_DATE = "2022-11-01"

SENSORS = [
    ("Knowledge Park III", "pm25", 20209),
    ("Knowledge Park III", "pm10", 20191),
    ("Knowledge Park III", "no2", 20177),
    ("Knowledge Park III", "o3", 20180),
    ("Knowledge Park III", "co", 20181),
    ("Knowledge Park III", "so2", 20227),

    ("Knowledge Park V", "pm25", 20242),
    ("Knowledge Park V", "pm10", 20241),
    ("Knowledge Park V", "no2", 20232),
    ("Knowledge Park V", "o3", 20237),
    ("Knowledge Park V", "co", 20230),
    ("Knowledge Park V", "so2", 20244),
]

ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIR = ROOT / "backend/data/processed/pollution"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "openaq_october_2022_coverage.csv"

session = requests.Session()
session.headers.update(HEADERS)

coverage_records = []

print("\nOPENAQ MONTHLY SENSOR COVERAGE ANALYSIS")
print("=" * 60)
print("Period:", START_DATE, "to", END_DATE)
print("Sensors:", len(SENSORS))

for area, parameter, sensor_id in SENSORS:

    print(
        f"\nChecking {area} | {parameter} | Sensor {sensor_id}"
    )

    url = f"{API_URL}/sensors/{sensor_id}/hours"

    page = 1
    limit = 1000
    sensor_count = 0
    daily_counts = {}

    while True:

        params = {
            "datetime_from": f"{START_DATE}T00:00:00Z",
            "datetime_to": f"{END_DATE}T00:00:00Z",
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
            break

        results = result.get("results", [])

        if not results:
            break

        for item in results:

            period = item.get("period") or {}
            start = period.get("datetimeFrom") or {}
            local_timestamp = start.get("local")

            if not local_timestamp:
                continue

            date = pd.Timestamp(local_timestamp).strftime("%Y-%m-%d")

            daily_counts[date] = daily_counts.get(date, 0) + 1
            sensor_count += 1

        if len(results) < limit:
            break

        page += 1

    print("Total records:", sensor_count)
    print("Days with measurements:", len(daily_counts))

    for date, count in daily_counts.items():

        coverage_records.append({
            "area_name": area,
            "parameter": parameter,
            "sensor_id": sensor_id,
            "date": date,
            "record_count": count
        })

df = pd.DataFrame(coverage_records)

if df.empty:
    raise SystemExit("No monthly coverage records retrieved.")

df.to_csv(OUTPUT_FILE, index=False)

# Build a date-by-sensor coverage matrix.
matrix = df.pivot_table(
    index="date",
    columns="sensor_id",
    values="record_count",
    aggfunc="sum",
    fill_value=0
)

# Include all expected sensor IDs.
for _, _, sensor_id in SENSORS:
    if sensor_id not in matrix.columns:
        matrix[sensor_id] = 0

matrix = matrix[[sensor_id for _, _, sensor_id in SENSORS]]

# Dates where every selected sensor has at least one record.
common_dates = matrix[
    (matrix > 0).all(axis=1)
]

print("\n" + "=" * 60)
print("COMMON DATE COVERAGE")
print("=" * 60)

if common_dates.empty:
    print("No date has records from all 12 sensors.")
else:
    print("Dates with records from all 12 sensors:")
    print(common_dates.to_string())

print("\nIndividual sensor coverage:")
print(
    df.groupby(["area_name", "parameter"])["record_count"]
    .sum()
    .to_string()
)

print("\nCoverage file:")
print(OUTPUT_FILE)

print("\nMONTHLY COVERAGE ANALYSIS COMPLETED")
