
import pandas as pd
from pathlib import Path


# -----------------------------------------
# PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = (
    PROJECT_ROOT / "backend/data/processed/traffic_features"
)

EDGE_FILE = DATA_DIR / "traffic_edge_features.csv"
TRIP_FILE = DATA_DIR / "traffic_trip_features.csv"


# -----------------------------------------
# VALIDATE EDGE DATA
# -----------------------------------------

print("\nTRAFFIC EDGE DATA VALIDATION")
print("----------------------------")

edge_df = pd.read_csv(EDGE_FILE, nrows=10000)

print("\nFirst 10,000 records loaded")

print("Columns:", list(edge_df.columns))

print("\nDataset preview:")
print(edge_df.head(5).to_string(index=False))

print("\nMissing values:")
print(edge_df.isnull().sum().to_string())

print("\nData types:")
print(edge_df.dtypes.to_string())

print("\nUnique road segments:", edge_df["id"].nunique())

print("\nUnique intervals:", edge_df[
    ["interval_begin", "interval_end"]
].drop_duplicates().shape[0])


# -----------------------------------------
# VALIDATE TRIP DATA
# -----------------------------------------

print("\n\nTRAFFIC TRIP DATA VALIDATION")
print("----------------------------")

trip_df = pd.read_csv(TRIP_FILE)

print("\nRecords:", len(trip_df))

print("\nColumns:", list(trip_df.columns))

print("\nMissing values:")
print(trip_df.isnull().sum().to_string())

print("\nTrip statistics:")

for column in [
    "duration",
    "routeLength",
    "waitingTime",
    "timeLoss"
]:

    if column in trip_df.columns:

        print(
            column,
            "Average:",
            round(trip_df[column].mean(), 2),
            "Minimum:",
            round(trip_df[column].min(), 2),
            "Maximum:",
            round(trip_df[column].max(), 2)
        )


print("\nVALIDATION INSPECTION COMPLETED")
