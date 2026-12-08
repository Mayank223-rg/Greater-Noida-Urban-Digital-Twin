
import pandas as pd
import numpy as np


def generate_traffic_data(rows=1000):
    """
    Generate sample traffic data for development
    and testing of the Urban Digital Twin.
    
    NOTE:
    These are synthetic values, not real traffic measurements.
    """

    np.random.seed(42)

    # Generate timestamps at 5-minute intervals
    timestamps = pd.date_range(
        start="2026-01-01 06:00:00",
        periods=rows,
        freq="5min"
    )

    # Road information
    roads = [
        "Road_A",
        "Road_B",
        "Road_C",
        "Road_D"
    ]

    road_ids = np.random.choice(roads, rows)

    # Vehicle count
    vehicle_count = np.random.randint(
        5, 120, rows
    )

    # Average vehicle speed (km/h)
    average_speed = np.random.uniform(
        10, 80, rows
    )

    # Traffic density (vehicles/km)
    traffic_density = np.random.uniform(
        10, 150, rows
    )

    # Queue length (vehicles)
    queue_length = np.random.randint(
        0, 80, rows
    )

    # Time-based congestion simulation
    hour = timestamps.hour

    peak_hour = np.isin(
        hour, [8, 9, 17, 18, 19]
    )

    congestion = np.where(
        peak_hour & (vehicle_count > 60),
        "High",
        np.where(
            vehicle_count > 35,
            "Medium",
            "Low"
        )
    )

    # Create DataFrame
    traffic_df = pd.DataFrame({
        "timestamp": timestamps,
        "road_id": road_ids,
        "vehicle_count": vehicle_count,
        "average_speed": average_speed.round(2),
        "traffic_density": traffic_density.round(2),
        "queue_length": queue_length,
        "congestion_level": congestion
    })

    return traffic_df


if __name__ == "__main__":

    traffic_df = generate_traffic_data()

    print("\nTRAFFIC DATASET")
    print(traffic_df.head())

    print("\nDATASET INFORMATION")
    print(traffic_df.info())

    # Save generated dataset
    traffic_df.to_csv(
        "backend/data/raw/traffic_data.csv",
        index=False
    )

    print("\nTraffic dataset saved successfully!")
