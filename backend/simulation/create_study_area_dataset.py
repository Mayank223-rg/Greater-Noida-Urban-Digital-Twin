
import pandas as pd
from pathlib import Path


# -----------------------------------------
# PROJECT PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EDGE_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/traffic_features/traffic_edge_features.csv"
)

ROAD_FILE = (
    PROJECT_ROOT
    / "backend/data/processed/study_area_roads.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend/data/processed/traffic_features"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "greater_noida_study_area_traffic.csv"

CHUNK_SIZE = 200_000


# -----------------------------------------
# LOAD STUDY AREA ROADS
# -----------------------------------------

print("\nGREATER NOIDA STUDY AREA DATASET")
print("--------------------------------")

roads = pd.read_csv(
    ROAD_FILE,
    dtype={"road_edge_id": "string"}
)

roads["road_edge_id"] = roads["road_edge_id"].str.strip()

if roads["road_edge_id"].duplicated().any():
    raise ValueError(
        "Duplicate road_edge_id values found. "
        "Please inspect the road reference dataset."
    )

road_ids = set(roads["road_edge_id"].dropna())

print("Study area roads:", len(road_ids))

print("\nRoads by area:")
print(roads.groupby("area_name").size().to_string())


# -----------------------------------------
# OUTPUT CONFIGURATION
# -----------------------------------------

first_chunk = True
total_records = 0
matched_roads = set()

print("\nFiltering SUMO edge data...")
print("Please wait...\n")


# -----------------------------------------
# STREAM ORIGINAL EDGE DATA
# -----------------------------------------

for chunk_number, chunk in enumerate(
    pd.read_csv(
        EDGE_FILE,
        dtype={"id": "string"},
        chunksize=CHUNK_SIZE
    ),
    start=1
):

    chunk["id"] = chunk["id"].str.strip()

    selected = chunk[
        chunk["id"].isin(road_ids)
    ].copy()

    if not selected.empty:

        selected = selected.merge(
            roads,
            left_on="id",
            right_on="road_edge_id",
            how="left",
            validate="many_to_one"
        )

        selected.drop(
            columns=["road_edge_id"],
            inplace=True
        )

        selected.to_csv(
            OUTPUT_FILE,
            index=False,
            mode="w" if first_chunk else "a",
            header=first_chunk
        )

        first_chunk = False

        total_records += len(selected)

        matched_roads.update(
            selected["id"].dropna().unique()
        )

    print(
        f"Chunks processed: {chunk_number} | "
        f"Selected records: {total_records:,}"
    )


# -----------------------------------------
# FINAL SUMMARY
# -----------------------------------------

print("\nSTUDY AREA EXTRACTION SUMMARY")
print("-----------------------------")

print("Reference roads:", len(road_ids))
print("Matched roads:", len(matched_roads))
print("Selected edge records:", f"{total_records:,}")

print("\nRoads by area:")
print(roads.groupby("area_name").size().to_string())

if OUTPUT_FILE.exists():

    size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)

    print("\nOutput file:", OUTPUT_FILE)
    print("File size (MB):", round(size_mb, 2))

print("\nSTUDY AREA DATASET CREATED")
