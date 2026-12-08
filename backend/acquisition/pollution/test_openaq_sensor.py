
import os
import requests

API_URL = "https://api.openaq.org/v3"
API_KEY = os.getenv("OPENAQ_API_KEY", "").strip()

if not API_KEY:
    raise SystemExit("OPENAQ_API_KEY is not configured.")

HEADERS = {"X-API-Key": API_KEY}
SENSOR_ID = 20209

tests = [
    {
        "name": "ONE DAY",
        "endpoint": "hours",
        "params": {
            "datetime_from": "2022-10-29T18:30:00Z",
            "datetime_to": "2022-10-30T18:30:00Z",
            "limit": 10,
            "page": 1
        }
    },
    {
        "name": "ONE MONTH",
        "endpoint": "hours",
        "params": {
            "datetime_from": "2022-10-01T00:00:00Z",
            "datetime_to": "2022-11-01T00:00:00Z",
            "limit": 10,
            "page": 1
        }
    },
    {
        "name": "FINAL COVERAGE PERIOD",
        "endpoint": "hours",
        "params": {
            "datetime_from": "2022-10-20T00:00:00Z",
            "datetime_to": "2022-11-01T00:00:00Z",
            "limit": 10,
            "page": 1
        }
    },
    {
        "name": "ONE MONTH ORIGINAL MEASUREMENTS",
        "endpoint": "measurements",
        "params": {
            "datetime_from": "2022-10-01T00:00:00Z",
            "datetime_to": "2022-11-01T00:00:00Z",
            "limit": 10,
            "page": 1
        }
    }
]

session = requests.Session()
session.headers.update(HEADERS)

print("\nOPENAQ HISTORICAL RANGE DIAGNOSTIC")
print("Sensor ID:", SENSOR_ID)

for test in tests:

    print("\n" + "=" * 55)
    print("TEST:", test["name"])
    print("=" * 55)

    url = (
        f"{API_URL}/sensors/{SENSOR_ID}/"
        f"{test['endpoint']}"
    )

    try:
        response = session.get(
            url,
            params=test["params"],
            timeout=45
        )

        print("HTTP status:", response.status_code)
        response.raise_for_status()

        data = response.json()
        results = data.get("results", [])

        print("API metadata:", data.get("meta"))
        print("Records returned:", len(results))

        for item in results[:3]:
            print("\nValue:", item.get("value"))
            print("Period:", item.get("period"))

    except requests.RequestException as error:
        print("Request failed:", error)

print("\nDIAGNOSTIC COMPLETED")
