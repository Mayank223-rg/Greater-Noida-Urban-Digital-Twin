
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_FILE = (
    PROJECT_ROOT / "backend" / "data" / "processed"
    / "study_area_roads.csv"
)

def main():
    print("\nSTUDY AREA ROAD DATA VALIDATION")
    print("--------------------------------")

    df = pd.read_csv(DATA_FILE)

    print("\nDataset shape:", df.shape)

    print("\nRecords by area:")
    print(df.groupby("area_name").size())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDuplicate area-road records:")
    print(
        df.duplicated(
            subset=["area_id", "road_edge_id"]
        ).sum()
    )

    print("\nRoad attribute checks:")
    print("Invalid road lengths:", (df["road_length_m"] <= 0).sum())
    print("Invalid speed limits:", (df["speed_limit_mps"] <= 0).sum())
    print("Invalid lane counts:", (df["lane_count"] <= 0).sum())

    print("\nRoad length summary (metres):")
    print(df["road_length_m"].describe())

    print("\nVALIDATION COMPLETED")

if __name__ == "__main__":
    main()
