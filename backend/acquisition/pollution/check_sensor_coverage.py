
import os
import requests

API_KEY = os.getenv("OPENAQ_API_KEY", "").strip()

if not API_KEY:
    raise SystemExit("OpenAQ API key not configured.")

HEADERS = {"X-API-Key": API_KEY}

SENSORS = {
    "Knowledge Park III": [
        20209, 20191, 20177, 20180, 20181, 20227
    ],
    "Knowledge Park V": [
        20242, 20241, 20232, 20237, 20230, 20244
    ]
}

BASE_URL = "https://api.openaq.org/v3"

print("\nOPENAQ SENSOR COVERAGE CHECK")
print("=" * 65)

for area, sensor_ids in SENSORS.items():

    print(f"\n{area}")
    print("-" * 65)

    for sensor_id in sensor_ids:

        url = f"{BASE_URL}/sensors/{sensor_id}"

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=30
            )

            response.raise_for_status()
            result = response.json().get("results", [])

            if not result:
                print(sensor_id, "| No sensor details returned")
                continue

            sensor = result[0]

            first = sensor.get("datetimeFirst") or {}
            last = sensor.get("datetimeLast") or {}
            parameter = sensor.get("parameter") or {}

            print(
                f"ID: {sensor_id} | "
                f"Pollutant: {parameter.get('name')} | "
                f"Units: {parameter.get('units')} | "
                f"First: {first.get('local')} | "
                f"Last: {last.get('local')}"
            )

        except requests.RequestException as error:
            print(f"ID: {sensor_id} | ERROR: {error}")

print("\nCOVERAGE CHECK COMPLETED")
