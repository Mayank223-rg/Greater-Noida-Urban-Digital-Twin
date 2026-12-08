
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004.csv"
)

df = pd.read_csv(FILE, low_memory=False)

print("\nUNIFIED URBAN DIGITAL TWIN DATASET VALIDATION")
print("=" * 70)

# Basic dimensions
print("\nDATASET OVERVIEW")
print("-" * 70)

print("Total records:", len(df))
print("Total columns:", len(df.columns))
print("Unique roads:", df["id"].nunique())
print("Study areas:", df["area_name"].nunique())
print("Unique hours:", df["hour"].nunique())

# Road-hour completeness
print("\nROAD-HOUR VALIDATION")
print("-" * 70)

duplicates = df.duplicated(
    subset=["id", "hour"]
).sum()

print("Duplicate road-hour records:", duplicates)

print(
    "Hours outside 0-23:",
    (~df["hour"].between(0, 23)).sum()
)

print(
    "Traffic source labels:",
    df["traffic_data_source"].value_counts().to_dict()
)

# Area-wise records
print("\nRECORDS PER STUDY AREA")
print("-" * 70)

print(df.groupby("area_name").size().to_string())

# Weather validation
print("\nWEATHER INTEGRATION")
print("-" * 70)

print(
    "Weather matched records:",
    df["weather_data_available"].sum()
)

print(
    "Missing weather records:",
    (~df["weather_data_available"]).sum()
)

# Pollution coverage
print("\nPOLLUTION INTEGRATION")
print("-" * 70)

print(
    "Pollution matched road-hour records:",
    df["pollution_data_available"].sum()
)

print(
    "Rows with sensor-area coverage:",
    df["pollution_sensor_coverage"].sum()
)

print("\nPOLLUTION COVERAGE BY AREA")

print(
    df.groupby("area_name")[
        ["pollution_sensor_coverage",
         "pollution_data_available"]
    ].sum().to_string()
)

# Individual pollutant availability
pollutants = ["co", "no2", "o3", "pm10", "pm25", "so2"]

print("\nPOLLUTANT AVAILABILITY")
print("-" * 70)

for pollutant in pollutants:
    print(
        pollutant.upper(),
        "available:",
        df[f"{pollutant}_available"].sum(),
        "| missing:",
        df[pollutant].isna().sum()
    )

# Missing environmental values
weather_features = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "surface_pressure",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
    "boundary_layer_height"
]

print("\nWEATHER MISSING VALUES")
print("-" * 70)
print(df[weather_features].isnull().sum().to_string())

# Traffic activity
print("\nTRAFFIC ACTIVITY")
print("-" * 70)

print(df["traffic_active"].value_counts().to_string())

# Dataset provenance
print("\nDATASET PROVENANCE")
print("-" * 70)

print("Dataset types:")
print(df["dataset_type"].value_counts().to_string())

print("\nVALIDATION COMPLETED")
