
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/study_area_roads.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/"
    / "speed_limit_anomalies.csv"
)

df = pd.read_csv(INPUT_FILE)

df["speed_limit_kmh"] = (
    df["speed_limit_mps"] * 3.6
)

# Flag unusually high speed limits for inspection.
anomalies = df[
    df["speed_limit_kmh"] > 100
].copy()

print("\nGREATER NOIDA SPEED LIMIT ANOMALY INSPECTION")
print("-------------------------------------------")

print("\nTotal road segments:", len(df))
print("Segments above 100 km/h:", len(anomalies))

print("\nAnomalies by area:")
print(
    anomalies.groupby("area_name")
    .size()
    .to_string()
)

print("\nDetailed suspicious records:")

columns = [
    "area_name",
    "road_edge_id",
    "road_length_m",
    "speed_limit_mps",
    "speed_limit_kmh",
    "lane_count",
    "from_junction",
    "to_junction"
]

print(
    anomalies[columns]
    .sort_values("speed_limit_kmh", ascending=False)
    .to_string(index=False)
)

anomalies.to_csv(OUTPUT_FILE, index=False)

print("\nSaved:", OUTPUT_FILE)
print("\nINSPECTION COMPLETED")
