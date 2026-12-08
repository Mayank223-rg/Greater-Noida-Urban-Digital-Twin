
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

TRAFFIC_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_hourly_traffic_ml.csv"
)

WEATHER_FILE = (
    ROOT / "backend/data/raw/real/weather/"
    "greater_noida_weather_20221004.csv"
)

POLLUTION_FILE = (
    ROOT / "backend/data/processed/pollution_features/"
    "greater_noida_pollution_hourly_20221004.csv"
)

OUTPUT_DIR = ROOT / "backend/data/processed/integrated"

OUTPUT_FILE = (
    OUTPUT_DIR / "greater_noida_unified_dataset_20221004.csv"
)

REFERENCE_DATE = "2022-10-04"

POLLUTANTS = ["co", "no2", "o3", "pm10", "pm25", "so2"]


def main():

    print("\nBUILDING UNIFIED URBAN DIGITAL TWIN DATASET")
    print("=" * 70)

    # --------------------------------------------------
    # 1. LOAD DATASETS
    # --------------------------------------------------

    print("\nLoading source datasets...")

    traffic = pd.read_csv(TRAFFIC_FILE)
    weather = pd.read_csv(WEATHER_FILE)
    pollution = pd.read_csv(POLLUTION_FILE)

    print("Traffic records:", len(traffic))
    print("Weather records:", len(weather))
    print("Pollution records:", len(pollution))

    # --------------------------------------------------
    # 2. PREPARE TRAFFIC DATA
    # --------------------------------------------------

    print("\nPreparing traffic dataset...")

    traffic["hour"] = pd.to_numeric(
        traffic["hour"], errors="raise"
    ).astype(int)

    if not traffic["hour"].between(0, 23).all():
        raise ValueError("Traffic contains hours outside 0-23.")

    traffic["reference_date"] = REFERENCE_DATE

    traffic["traffic_data_source"] = (
        "SUMO_SYNTHETIC_SIMULATION"
    )

    # --------------------------------------------------
    # 3. PREPARE WEATHER DATA
    # --------------------------------------------------

    print("Preparing weather dataset...")

    weather["time"] = pd.to_datetime(weather["time"])

    weather["hour"] = weather["time"].dt.hour

    weather = weather.rename(
        columns={
            "data_source": "weather_data_source"
        }
    )

    weather_features = [
        "area_name",
        "hour",
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "surface_pressure",
        "wind_speed_10m",
        "wind_direction_10m",
        "cloud_cover",
        "boundary_layer_height",
        "weather_data_source"
    ]

    weather = weather[weather_features].copy()

    if weather.duplicated(
        subset=["area_name", "hour"]
    ).any():
        raise ValueError(
            "Duplicate area-hour records found in weather data."
        )

    # --------------------------------------------------
    # 4. PREPARE POLLUTION DATA
    # --------------------------------------------------

    print("Preparing pollution dataset...")

    pollution["timestamp_start_local"] = pd.to_datetime(
        pollution["timestamp_start_local"]
    )

    pollution["hour"] = (
        pollution["timestamp_start_local"].dt.hour
    )

    if pollution.duplicated(
        subset=["area_name", "hour", "parameter"]
    ).any():
        raise ValueError(
            "Duplicate area-hour-pollutant records found."
        )

    pollution_wide = pollution.pivot(
        index=["area_name", "hour"],
        columns="parameter",
        values="value"
    ).reset_index()

    pollution_wide.columns.name = None

    # Ensure all six pollutant columns exist.
    for pollutant in POLLUTANTS:
        if pollutant not in pollution_wide.columns:
            pollution_wide[pollutant] = pd.NA

    pollution_wide = pollution_wide[
        ["area_name", "hour"] + POLLUTANTS
    ]

    # Add individual measurement availability indicators.
    for pollutant in POLLUTANTS:
        pollution_wide[
            f"{pollutant}_available"
        ] = pollution_wide[pollutant].notna()

    # --------------------------------------------------
    # 5. MERGE WEATHER WITH TRAFFIC
    # --------------------------------------------------

    print("Merging weather with traffic...")

    unified = traffic.merge(
        weather,
        on=["area_name", "hour"],
        how="left",
        validate="many_to_one",
        indicator="_weather_merge"
    )

    unified["weather_data_available"] = (
        unified["_weather_merge"] == "both"
    )

    unified = unified.drop(
        columns=["_weather_merge"]
    )

    # --------------------------------------------------
    # 6. MERGE POLLUTION WITH TRAFFIC + WEATHER
    # --------------------------------------------------

    print("Merging pollution with unified dataset...")

    unified = unified.merge(
        pollution_wide,
        on=["area_name", "hour"],
        how="left",
        validate="many_to_one",
        indicator="_pollution_merge"
    )

    unified["pollution_sensor_coverage"] = (
        unified["area_name"].isin(
            ["Knowledge Park III", "Knowledge Park V"]
        )
    )

    unified["pollution_data_available"] = (
        unified["_pollution_merge"] == "both"
    )

    unified = unified.drop(
        columns=["_pollution_merge"]
    )

    # --------------------------------------------------
    # 7. ADD DATA PROVENANCE
    # --------------------------------------------------

    unified["weather_reference_date"] = REFERENCE_DATE
    unified["pollution_reference_date"] = REFERENCE_DATE

    unified["dataset_type"] = (
        "HYBRID_SYNTHETIC_AND_HISTORICAL"
    )

    # --------------------------------------------------
    # 8. VALIDATE MERGED DATASET
    # --------------------------------------------------

    print("\nUNIFIED DATASET VALIDATION")
    print("-" * 70)

    print("Original traffic records:", len(traffic))
    print("Unified records:", len(unified))

    if len(unified) != len(traffic):
        raise ValueError(
            "Record count changed during integration."
        )

    if unified.duplicated(
        subset=["id", "hour"]
    ).any():
        raise ValueError(
            "Duplicate road-hour records found."
        )

    print(
        "Unique road segments:",
        unified["id"].nunique()
    )

    print(
        "Study areas:",
        unified["area_name"].nunique()
    )

    print(
        "Unique hours:",
        unified["hour"].nunique()
    )

    print(
        "Weather records matched:",
        unified["weather_data_available"].sum()
    )

    print(
        "Pollution records matched:",
        unified["pollution_data_available"].sum()
    )

    print("\nPOLLUTION COVERAGE BY AREA")
    print("-" * 70)

    print(
        unified.groupby("area_name")[
            "pollution_data_available"
        ].sum().to_string()
    )

    print("\nMISSING VALUES IN ENVIRONMENTAL FEATURES")
    print("-" * 70)

    environmental_features = [
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "surface_pressure",
        "wind_speed_10m",
        "wind_direction_10m",
        "cloud_cover",
        "boundary_layer_height"
    ] + POLLUTANTS

    print(
        unified[environmental_features]
        .isnull()
        .sum()
        .to_string()
    )

    # --------------------------------------------------
    # 9. SAVE UNIFIED DATASET
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    unified.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nOUTPUT SUMMARY")
    print("-" * 70)

    print("Final shape:", unified.shape)
    print("Output file:", OUTPUT_FILE)

    print("\nUNIFIED DATASET BUILD COMPLETED")


if __name__ == "__main__":
    main()
