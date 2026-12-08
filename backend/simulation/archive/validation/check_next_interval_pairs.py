import pandas as pd

FILE = "backend/data/processed/traffic_features/greater_noida_traffic_ml.csv"

df = pd.read_csv(
    FILE,
    usecols=[
        "id", "area_name", "timestamp_seconds",
        "traffic_observed", "speed_kmh"
    ]
)

df = df.sort_values(["id", "timestamp_seconds"]).copy()

# Get the next five-minute observation for each road
df["next_timestamp"] = df.groupby("id")["timestamp_seconds"].shift(-1)
df["next_speed"] = df.groupby("id")["speed_kmh"].shift(-1)
df["next_observed"] = df.groupby("id")["traffic_observed"].shift(-1)

# A valid prediction pair requires consecutive five-minute intervals
valid = df[
    (df["traffic_observed"] == 1) &
    (df["next_observed"] == 1) &
    ((df["next_timestamp"] - df["timestamp_seconds"]) == 300) &
    (df["next_speed"].notna())
].copy()

print("\n========== NEXT-INTERVAL PREDICTION CHECK ==========")
print("Total source records:", len(df))
print("Valid consecutive active pairs:", len(valid))
print("Unique roads with valid pairs:", valid["id"].nunique())

print("\n========== VALID PAIRS BY AREA ==========")
print(
    valid.groupby("area_name")
    .agg(
        valid_pairs=("next_speed", "count"),
        unique_roads=("id", "nunique")
    )
    .to_string()
)

print("\n========== PAIR COVERAGE ==========")
print("Active records:", int((df["traffic_observed"] == 1).sum()))
print("Valid pair percentage:",
      round(len(valid) / max(1, (df["traffic_observed"] == 1).sum()) * 100, 2), "%")

print("\nDIAGNOSTIC COMPLETED")
