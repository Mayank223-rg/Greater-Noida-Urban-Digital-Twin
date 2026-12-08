
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "backend/data/processed/study_area_roads_clean.csv"
)

df = pd.read_csv(FILE)

df["speed_limit_kmh"] = df["speed_limit_mps"] * 3.6

print("\nCLEAN ROAD DATASET VALIDATION")
print("--------------------------------")

print("Total road segments:", len(df))
print("Unique road IDs:", df["road_edge_id"].nunique())

print("\nSpeed limit summary (km/h):")
print(df["speed_limit_kmh"].describe().round(2))

print("\nSegments above 110 km/h:")
print(
    df[df["speed_limit_kmh"] > 110][
        ["area_name", "road_edge_id", "speed_limit_kmh"]
    ].to_string(index=False)
)

print("\nMissing values:", int(df.isnull().sum().sum()))

print("\nRoad segments by area:")
print(df["area_name"].value_counts().to_string())

print("\nCLEAN ROAD VALIDATION COMPLETED")
