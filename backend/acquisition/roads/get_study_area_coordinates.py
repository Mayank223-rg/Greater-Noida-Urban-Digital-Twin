
import requests
import pandas as pd

from pathlib import Path
import time

PROJECT_ROOT = Path(__file__).resolve().parents[3]

CSV_FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "reference"
    / "study_areas.csv"
)

df = pd.read_csv(CSV_FILE)

# Search names for the four Greater Noida locations
SEARCH_NAMES = [
    "Knowledge Park III Greater Noida Uttar Pradesh",
    "Rajesh Pilot Chowk Greater Noida",
    "Pari Chowk Greater Noida",
    "Surajpur Greater Noida Uttar Pradesh"
]

URL = "https://nominatim.openstreetmap.org/search"

headers = {
    "User-Agent": "UrbanDigitalTwinResearch/1.0"
}

for index, query in enumerate(SEARCH_NAMES):

    print("\nSearching:", query)

    params = {
        "q": query,
        "format": "jsonv2",
        "limit": 5,
        "countrycodes": "in"
    }

    response = requests.get(
        URL,
        params=params,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    results = response.json()

    if not results:
        print("No matching location found.")
        continue

    for number, result in enumerate(results, start=1):

        print(f"\nOption {number}")
        print("Name:", result.get("display_name"))
        print("Latitude:", result.get("lat"))
        print("Longitude:", result.get("lon"))

    time.sleep(1)

print("\nCOORDINATE SEARCH COMPLETED")
print("Review the results before updating the CSV.")
