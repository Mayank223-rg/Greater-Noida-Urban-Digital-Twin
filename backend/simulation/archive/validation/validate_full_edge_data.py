
import pandas as pd
from pathlib import Path


# -----------------------------------------
# PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EDGE_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/traffic_features/traffic_edge_features.csv"
)

CHUNK_SIZE = 200_000


# -----------------------------------------
# VALIDATION COUNTERS
# -----------------------------------------

total_records = 0
active_records = 0
empty_records = 0
valid_speed_records = 0

total_entered = 0
total_arrived = 0

unique_edges = set()
unique_intervals = set()

minimum_time = None
maximum_time = None


# -----------------------------------------
# READ CSV IN CHUNKS
# -----------------------------------------

print("\nFULL EDGE DATASET VALIDATION")
print("-----------------------------")
print("Reading CSV in chunks...")

columns = [
    "interval_begin",
    "interval_end",
    "id",
    "sampledSeconds",
    "speed",
    "entered",
    "arrived"
]

for chunk in pd.read_csv(
    EDGE_FILE,
    usecols=columns,
    chunksize=CHUNK_SIZE
):

    total_records += len(chunk)

    sampled = pd.to_numeric(
        chunk["sampledSeconds"],
        errors="coerce"
    ).fillna(0)

    active_mask = sampled > 0

    active_records += int(active_mask.sum())
    empty_records += int((~active_mask).sum())

    valid_speed_records += int(
        pd.to_numeric(
            chunk["speed"],
            errors="coerce"
        ).notna().sum()
    )

    total_entered += pd.to_numeric(
        chunk["entered"],
        errors="coerce"
    ).fillna(0).sum()

    total_arrived += pd.to_numeric(
        chunk["arrived"],
        errors="coerce"
    ).fillna(0).sum()

    unique_edges.update(
        chunk["id"].dropna().unique()
    )

    intervals = chunk[
        ["interval_begin", "interval_end"]
    ].drop_duplicates()

    unique_intervals.update(
        map(tuple, intervals.values.tolist())
    )

    chunk_min = chunk["interval_begin"].min()
    chunk_max = chunk["interval_end"].max()

    if chunk_min is not None:
        minimum_time = (
            chunk_min if minimum_time is None
            else min(minimum_time, chunk_min)
        )

    if chunk_max is not None:
        maximum_time = (
            chunk_max if maximum_time is None
            else max(maximum_time, chunk_max)
        )

    print(
        f"Records scanned: {total_records:,}"
    )


# -----------------------------------------
# FINAL REPORT
# -----------------------------------------

print("\nFULL DATASET VALIDATION RESULTS")
print("--------------------------------")

print("Total edge records:", f"{total_records:,}")
print("Unique road edges:", f"{len(unique_edges):,}")
print("Unique time intervals:", len(unique_intervals))

print("\nTRAFFIC ACTIVITY")

print("Records with traffic:", f"{active_records:,}")
print("Records without traffic:", f"{empty_records:,}")
print("Records with valid speed:", f"{valid_speed_records:,}")

print("\nTIME COVERAGE")

print("First interval:", minimum_time)
print("Final interval:", maximum_time)

print("\nVEHICLE COUNTS")

print("Total vehicles entered:", int(total_entered))
print("Total vehicles arrived:", int(total_arrived))

if total_records:
    print(
        "\nActive record percentage:",
        round(active_records / total_records * 100, 2),
        "%"
    )

print("\nFULL EDGE VALIDATION COMPLETED")
