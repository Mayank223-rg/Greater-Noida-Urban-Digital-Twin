
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004.csv"
)

def main():

    print("\nFINAL UNIFIED DATASET VALIDATION")
    print("=" * 65)

    df = pd.read_csv(FILE)

    print("Total records:", len(df))
    print("Total columns:", len(df.columns))
    print("Unique roads:", df["id"].nunique())
    print("Study areas:", df["area_name"].nunique())
    print("Unique hours:", df["hour"].nunique())

    print("\nDUPLICATE ROAD-HOUR RECORDS:")
    duplicates = df.duplicated(["id", "hour"]).sum()
    print(duplicates)

    print("\nTRAFFIC ACTIVITY:")
    if "traffic_active" in df.columns:
        print(df["traffic_active"].value_counts().to_string())

    print("\nWEATHER COVERAGE:")
    if "weather_data_available" in df.columns:
        print(df["weather_data_available"].value_counts().to_string())

    print("\nPOLLUTION COVERAGE:")
    if "pollution_data_available" in df.columns:
        print(df["pollution_data_available"].value_counts().to_string())

    print("\nPOLLUTION BY STUDY AREA:")
    if "pollution_data_available" in df.columns:
        print(
            df.groupby("area_name")["pollution_data_available"]
            .sum().to_string()
        )

    print("\nMISSING ENVIRONMENTAL VALUES:")
    features = [
        c for c in df.columns
        if c in [
            "temperature_2m", "relative_humidity_2m",
            "dew_point_2m", "precipitation",
            "surface_pressure", "wind_speed_10m",
            "wind_direction_10m", "cloud_cover",
            "boundary_layer_height",
            "co", "no2", "o3", "pm10", "pm25", "so2"
        ]
    ]
    print(df[features].isna().sum().to_string())

    print("\nVALIDATION RESULT:")
    if duplicates == 0 and len(df) == 96576:
        print("PASS - Unified dataset structure is valid.")
    else:
        print("REVIEW REQUIRED - Check duplicates or record count.")

    print("\nVALIDATION COMPLETED")


if __name__ == "__main__":
    main()
