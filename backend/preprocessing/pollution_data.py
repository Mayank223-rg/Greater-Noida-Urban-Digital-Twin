

import pandas as pd
import numpy as np
import os


def generate_pollution_data(
    traffic_path="backend/data/raw/traffic_data.csv",
    weather_path="backend/data/raw/weather_data.csv"
):
    """
    Generate synthetic air pollution data using
    traffic and weather information.

    IMPORTANT:
    Generated pollutant values are synthetic estimates,
    not actual measured air-quality observations.
    """

    # Load traffic dataset
    traffic_df = pd.read_csv(traffic_path)

    # Load weather dataset
    weather_df = pd.read_csv(weather_path)

    # Convert timestamps into datetime format
    traffic_df["timestamp"] = pd.to_datetime(
        traffic_df["timestamp"]
    )

    weather_df["timestamp"] = pd.to_datetime(
        weather_df["timestamp"]
    )

    # Combine traffic and weather information
    combined_df = pd.merge(
        traffic_df,
        weather_df,
        on="timestamp",
        how="inner"
    )

    if combined_df.empty:
        raise ValueError(
            "No matching timestamps found in traffic "
            "and weather datasets."
        )

    # Extract input variables
    vehicle_count = combined_df["vehicle_count"]

    traffic_density = combined_df["traffic_density"]

    wind_speed = combined_df["wind_speed"]

    humidity = combined_df["humidity"]

    rainfall = combined_df["rainfall"]

    # Use a reproducible random generator
    rng = np.random.default_rng(42)

    # Estimate PM2.5 concentration (micrograms/m3)
    pm25 = (
        12
        + 0.12 * traffic_density
        + 0.08 * vehicle_count
        - 0.18 * wind_speed
        + 0.025 * humidity
        - 0.7 * rainfall
        + rng.normal(0, 2, len(combined_df))
    )

    # Estimate PM10 concentration (micrograms/m3)
    pm10 = (
        22
        + 0.18 * traffic_density
        + 0.12 * vehicle_count
        - 0.25 * wind_speed
        - 0.9 * rainfall
        + rng.normal(0, 3, len(combined_df))
    )

    # Estimate NO2 concentration (micrograms/m3)
    no2 = (
        8
        + 0.16 * traffic_density
        + 0.10 * vehicle_count
        - 0.12 * wind_speed
        + rng.normal(0, 2, len(combined_df))
    )

    # Estimate CO concentration (mg/m3)
    co = (
        0.3
        + 0.004 * traffic_density
        + 0.003 * vehicle_count
        - 0.003 * wind_speed
        + rng.normal(0, 0.08, len(combined_df))
    )

    # Prevent negative pollutant concentrations
    combined_df["PM2.5"] = np.maximum(pm25, 0).round(2)

    combined_df["PM10"] = np.maximum(pm10, 0).round(2)

    combined_df["NO2"] = np.maximum(no2, 0).round(2)

    combined_df["CO"] = np.maximum(co, 0).round(3)

    # Select final pollution dataset columns
    pollution_df = combined_df[
        [
            "timestamp",
            "road_id",
            "PM2.5",
            "PM10",
            "NO2",
            "CO"
        ]
    ].copy()

    return pollution_df


if __name__ == "__main__":

    # Generate pollution dataset
    pollution_df = generate_pollution_data()

    print("\nPOLLUTION DATASET")

    print(pollution_df.head())

    print("\nDATASET INFORMATION")

    pollution_df.info()

    # Create output directory
    os.makedirs(
        "backend/data/raw",
        exist_ok=True
    )

    # Save pollution dataset
    pollution_df.to_csv(
        "backend/data/raw/pollution_data.csv",
        index=False
    )

    print("\nPollution dataset generated successfully!")

    print(
        "\nTotal pollution records:",
        len(pollution_df)
    )
