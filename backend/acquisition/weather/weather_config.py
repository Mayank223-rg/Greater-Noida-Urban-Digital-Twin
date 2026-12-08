
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "weather"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2025-12-01"
END_DATE = "2026-11-30"

TIMEZONE = "Asia/Kolkata"

WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m"
]

if __name__ == "__main__":
    print("WEATHER CONFIGURATION")
    print("---------------------")
    print("Output directory:", OUTPUT_DIR)
    print("Start date:", START_DATE)
    print("End date:", END_DATE)
    print("Variables:", WEATHER_VARIABLES)
    print("Weather configuration ready!")
