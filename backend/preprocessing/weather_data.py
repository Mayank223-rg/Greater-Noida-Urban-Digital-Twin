
import pandas as pd
import numpy as np
import os


def generate_weather_data(rows=1000):
    """
    Generate sample weather data for the
    Urban Digital Twin project.

    NOTE:
    These are synthetic weather values
    for development and testing.
    """

    # Set random seed for reproducibility
    np.random.seed(42)

    # Generate timestamps at 5-minute intervals.
    # These match the traffic dataset timestamps.
    timestamps = pd.date_range(
        start="2026-01-01 06:00:00",
        periods=rows,
        freq="5min"
    )

    # Extract hour for weather pattern generation
    hour = timestamps.hour

    # Temperature in Celsius
    temperature = (
        25
        + 5 * np.sin(2 * np.pi * (hour - 6) / 24)
        + np.random.normal(0, 1.5, rows)
    )

    # Relative humidity in percentage
    humidity = np.random.uniform(
        35, 90, rows
    )

    # Wind speed in km/h
    wind_speed = np.random.uniform(
        2, 25, rows
    )

    # Rainfall in millimeters
    rainfall = np.random.choice(
        [0, 0, 0, 0, 0.5, 1.0, 2.0, 5.0],
        size=rows
    )

    # Atmospheric pressure in hPa
    atmospheric_pressure = np.random.normal(
        1013, 5, rows
    )

    # Determine weather condition
    weather_condition = np.where(
        rainfall >= 2,
        "Rainy",
        np.where(
            rainfall > 0,
            "Light Rain",
            "Clear"
        )
    )

    # Create weather DataFrame
    weather_df = pd.DataFrame({

        "timestamp": timestamps,

        "temperature": temperature.round(2),

        "humidity": humidity.round(2),

        "wind_speed": wind_speed.round(2),

        "rainfall": rainfall,

        "atmospheric_pressure": atmospheric_pressure.round(2),

        "weather_condition": weather_condition
    })

    return weather_df


if __name__ == "__main__":

    # Generate weather dataset
    weather_df = generate_weather_data()

    print("\nWEATHER DATASET")
    print(weather_df.head())

    print("\nDATASET INFORMATION")
    weather_df.info()

    # Create output directory if it doesn't exist
    os.makedirs(
        "backend/data/raw",
        exist_ok=True
    )

    # Save dataset
    weather_df.to_csv(
        "backend/data/raw/weather_data.csv",
        index=False
    )

    print("\nWeather dataset saved successfully!")
