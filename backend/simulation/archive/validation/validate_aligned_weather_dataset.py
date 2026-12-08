
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend/data/raw/real/weather/"
    "greater_noida_weather_20221004.csv"
)

df = pd.read_csv(FILE)

df["time"] = pd.to_datetime(df["time"])

print("\nALIGNED WEATHER DATASET VALIDATION")
print("=" * 65)

print("Total records:", len(df))
print("Total columns:", len(df.columns))
print("Study areas:", df["area_name"].nunique())
print("Unique timestamps:", df["time"].nunique())

print("\nRECORDS PER AREA")
print("-" * 65)
print(df.groupby("area_name").size().to_string())

print("\nMISSING VALUES")
print("-" * 65)
print(df.isnull().sum().to_string())

print("\nDUPLICATE CHECK")
print("-" * 65)

duplicates = df.duplicated(
    subset=["area_name", "time"]
).sum()

print("Duplicate area-time records:", duplicates)

print("\nDATE VALIDATION")
print("-" * 65)

print("Earliest timestamp:", df["time"].min())
print("Latest timestamp:", df["time"].max())

print(
    "Records outside selected date:",
    (df["time"].dt.date != pd.Timestamp("2022-10-04").date()).sum()
)

print("\nWEATHER VARIABLE STATISTICS")
print("-" * 65)

variables = [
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

print(
    df[variables]
    .describe()
    .round(2)
    .to_string()
)

print("\nVALIDATION COMPLETED")
