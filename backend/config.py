from pathlib import Path

# Main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Data folders
DATA_DIR = PROJECT_ROOT / "backend" / "data"

RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
REFERENCE_DATA_DIR = DATA_DIR / "reference"

# Study area file
STUDY_AREAS_FILE = REFERENCE_DATA_DIR / "study_areas.csv"

# Research period
START_DATE = "2025-12-01"
END_DATE = "2026-11-30"

# Project settings
TIMEZONE = "Asia/Kolkata"
TRAFFIC_INTERVAL_MINUTES = 15

NUMBER_OF_STUDY_AREAS = 4

if __name__ == "__main__":
    print("PROJECT CONFIGURATION")
    print("---------------------")
    print("Project root:", PROJECT_ROOT)
    print("Data directory:", DATA_DIR)
    print("Study areas:", STUDY_AREAS_FILE)
    print("Research period:", START_DATE, "to", END_DATE)
    print("Configuration loaded successfully!")