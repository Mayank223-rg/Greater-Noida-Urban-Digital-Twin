import pandas as pd

files = {
    "UNIFIED DATASET":
        "backend/data/processed/integrated/greater_noida_unified_dataset_20221004.csv",

    "WEATHER DATA":
        "backend/data/raw/real/weather/greater_noida_weather_20221004.csv",

    "POLLUTION DATA":
        "backend/data/processed/pollution_features/greater_noida_pollution_hourly_20221004.csv"
}

for name, path in files.items():
    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    df = pd.read_csv(path, nrows=3)

    print("Columns:")
    print(df.columns.tolist())

    print("\nSample:")
    print(df.head(2).to_string(index=False))

    print("\nShape preview:", df.shape)
