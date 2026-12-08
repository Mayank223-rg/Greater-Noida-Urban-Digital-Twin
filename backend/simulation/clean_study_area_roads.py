
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ROAD_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/study_area_roads.csv"
)

ANOMALY_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/network_speed_anomaly_details.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/study_area_roads_clean.csv"
)

print("\nSTUDY AREA ROAD DATA CLEANING")
print("--------------------------------")

roads = pd.read_csv(ROAD_FILE)
anomalies = pd.read_csv(ANOMALY_FILE)

# Identify railway edges from the SUMO network inspection
railway_ids = set(
    anomalies.loc[
        anomalies["network_type"].eq("railway.rail"),
        "road_edge_id"
    ].astype(str)
)

# Remove only confirmed railway segments
clean_roads = roads[
    ~roads["road_edge_id"].astype(str).isin(railway_ids)
].copy()

clean_roads.to_csv(OUTPUT_FILE, index=False)

print("Original road records:", len(roads))
print("Confirmed railway records removed:", len(railway_ids))
print("Clean road records:", len(clean_roads))

print("\nRemaining records by area:")
print(clean_roads["area_name"].value_counts().to_string())

print("\nMissing values:")
print(clean_roads.isnull().sum().to_string())

print("\nSaved:", OUTPUT_FILE)
print("\nROAD DATA CLEANING COMPLETED")
