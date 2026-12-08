
import os
import requests

from pathlib import Path
from dotenv import load_dotenv

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Load API key from .env
load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("OPENAQ_API_KEY")

if not API_KEY:
    print("ERROR: OpenAQ API key not found.")
    print("Please check your .env file.")
    raise SystemExit(1)

# OpenAQ API v3 endpoint
URL = "https://api.openaq.org/v3/locations"

headers = {
    "X-API-Key": API_KEY
}

params = {
    "limit": 1,
    "page": 1
}

try:
    print("Connecting to OpenAQ...")

    response = requests.get(
        URL,
        headers=headers,
        params=params,
        timeout=30
    )

    if response.status_code == 200:
        data = response.json()

        print("\nSUCCESS!")
        print("OpenAQ API connection established.")

        results = data.get("results", [])
        print("Records returned:", len(results))

        print("\nYour API key is working correctly.")

    elif response.status_code == 401:
        print("ERROR: API key authentication failed.")
        print("Check your .env file and API key.")

    else:
        print("API request failed.")
        print("Status code:", response.status_code)
        print("Response:", response.text[:500])

except requests.exceptions.RequestException as error:
    print("Connection error:", error)
