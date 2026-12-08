
import os
import requests

API_KEY = os.getenv("OPENAQ_API_KEY", "").strip()

if not API_KEY:
    raise SystemExit("OpenAQ API key not found.")

BASE_URL = "https://api.openaq.org/v3"

HEADERS = {
    "X-API-Key": API_KEY
}

STATIONS = {
    "Knowledge Park III": 6978,
    "Knowledge Park V": 6986
}

for station_name, location_id in STATIONS.items():

    print("\n" + "=" * 55)
    print(station_name)
    print("=" * 55)

    url = f"{BASE_URL}/locations/{location_id}/sensors"

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

    except requests.RequestException as error:
        print("Request failed:", error)
        continue

    results = data.get("results", [])

    if not results:
        print("No sensors returned.")
        continue

    print("Total sensors:", len(results))

    for sensor in results:

        parameter = sensor.get("parameter", {})

        print(
            "Sensor ID:",
            sensor.get("id"),
            "| Parameter:",
            parameter.get("name"),
            "| Units:",
            parameter.get("units")
        )

print("\nSensor identification completed.")
