import pandas as pd
from pathlib import Path

files = {
    "CLEAN STUDY AREA ROADS":
        "backend/data/processed/study_area_roads_clean.csv",

    "STUDY AREA ROADS":
        "backend/data/processed/study_area_roads.csv",

    "TRAFFIC DATA":
        "backend/data/processed/traffic_features/greater_noida_traffic_ml.csv"
}

for name, path in files.items():
    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    df = pd.read_csv(path, nrows=5)

    print("Columns:", df.columns.tolist())
    print("\nSample:")
    print(df.head(2).to_string(index=False))
