
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

FILE_PATH = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "weather"
    / "greater_noida_weather_hourly.csv"
)

df = pd.read_csv(FILE_PATH)

print("\nWEATHER DATA VALIDATION")
print("=======================")

print("\nDATASET SHAPE:")
print(df.shape)

print("\nRECORDS BY AREA:")
print(df.groupby("area_name").size())

print("\nDATE RANGE:")
print("Start:", df["time"].min())
print("End:", df["time"].max())

print("\nMISSING VALUES:")
print(df.isnull().sum())

print("\nDUPLICATE AREA-TIME RECORDS:")
print(
    df.duplicated(
        subset=["area_id", "time"]
    ).sum()
)

print("\nWEATHER VARIABLES SUMMARY:")
print(
    df[
        [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "surface_pressure",
            "wind_speed_10m",
            "wind_direction_10m"
        ]
    ].describe().round(2)
)

print("\nVALIDATION COMPLETED")
