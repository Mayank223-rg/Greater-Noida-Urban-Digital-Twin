
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT / "backend" / "data" / "raw" / "real"
    / "pollution" / "satellite"
    / "pm25-full_rel-2026-10-r1_s-1.0_mb-1.5.1.nc"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "backend" / "data" / "processed"
    / "pollution_features"
)

OUTPUT_FILE = OUTPUT_DIR / (
    "greater_noida_satellite_pm25_daily_20180801_20260930.csv"
)

# Verified study-area coordinates and satellite grid indices
AREAS = [
    {
        "area_id": "A1",
        "area_name": "Knowledge Park III",
        "latitude": 28.47852,
        "longitude": 77.48144,
        "grid_x": 94,
        "grid_y": 231,
    },
    {
        "area_id": "A2",
        "area_name": "Knowledge Park V",
        "latitude": 28.55620,
        "longitude": 77.47920,
        "grid_x": 94,
        "grid_y": 232,
    },
    {
        "area_id": "A3",
        "area_name": "Pari Chowk",
        "latitude": 28.465258,
        "longitude": 77.510928,
        "grid_x": 94,
        "grid_y": 231,
    },
    {
        "area_id": "A4",
        "area_name": "Surajpur",
        "latitude": 28.50880,
        "longitude": 77.47510,
        "grid_x": 94,
        "grid_y": 232,
    },
]

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    records = []

    with xr.open_dataset(INPUT_FILE) as ds:

        if "pm25" not in ds.data_vars:
            raise ValueError("PM2.5 variable not found.")

        dates = pd.to_datetime(ds.time.values)

        spacing_x = abs(float(ds.x.values[1] - ds.x.values[0]))
        spacing_y = abs(float(ds.y.values[1] - ds.y.values[0]))

        if not (
            np.isclose(spacing_x, 10000)
            and np.isclose(spacing_y, 10000)
        ):
            raise ValueError("Unexpected satellite grid spacing.")

        # Extract each distinct grid cell only once.
        cell_data = {}

        for area in AREAS:
            key = (area["grid_x"], area["grid_y"])

            if key not in cell_data:
                cell_data[key] = np.asarray(
                    ds.pm25.isel(
                        x=area["grid_x"],
                        y=area["grid_y"]
                    ).values,
                    dtype=np.float64
                )

        # Count areas sharing each grid cell.
        shared_counts = {}

        for area in AREAS:
            key = (area["grid_x"], area["grid_y"])
            shared_counts[key] = shared_counts.get(key, 0) + 1

        for area in AREAS:
            key = (area["grid_x"], area["grid_y"])
            values = cell_data[key]

            if len(values) != len(dates):
                raise ValueError("Date and measurement lengths differ.")

            x_center = float(ds.x.values[area["grid_x"]])
            y_center = float(ds.y.values[area["grid_y"]])

            for date, value in zip(dates, values):

                valid = bool(np.isfinite(value))

                records.append({
                    "date": pd.Timestamp(date).strftime("%Y-%m-%d"),
                    "area_id": area["area_id"],
                    "area_name": area["area_name"],
                    "latitude": area["latitude"],
                    "longitude": area["longitude"],
                    "pm25": float(value) if valid else np.nan,
                    "pm25_unit": "ug/m3",
                    "source_type": "gridded_estimate",
                    "source_product": "CREA South Asia PM2.5 India",
                    "source_version": "2026-10-r1_s-1.0_mb-1.5.1",
                    "temporal_resolution": "daily",
                    "spatial_resolution_m": 10000,
                    "grid_x_index": area["grid_x"],
                    "grid_y_index": area["grid_y"],
                    "grid_x_center_m": x_center,
                    "grid_y_center_m": y_center,
                    "grid_cell_shared_area_count": shared_counts[key],
                    "observation_valid": valid,
                    "extreme_value_review_flag": (
                        bool(valid and value > 300)
                    ),
                })

    df = pd.DataFrame(records)
    df = df.sort_values(
        ["date", "area_id"]
    ).reset_index(drop=True)

    # Validation
    expected_rows = len(dates) * len(AREAS)

    if len(df) != expected_rows:
        raise ValueError(
            f"Expected {expected_rows} rows, found {len(df)}"
        )

    if df.duplicated(["date", "area_id"]).any():
        raise ValueError("Duplicate date-area records found.")

    counts = df.groupby("area_name").size()

    if not (counts == len(dates)).all():
        raise ValueError("Incomplete area coverage.")

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print("\nSATELLITE PM2.5 EXTRACTION COMPLETE")
    print("-----------------------------------")
    print("Output:", OUTPUT_FILE)
    print("Total records:", len(df))
    print("Study areas:", df["area_name"].nunique())
    print("Unique grid cells:", df[
        ["grid_x_index", "grid_y_index"]
    ].drop_duplicates().shape[0])
    print("Date range:", df["date"].min(), "to", df["date"].max())
    print("Missing values:", int(df["pm25"].isna().sum()))
    print(
        "Extreme values flagged:",
        int(df["extreme_value_review_flag"].sum())
    )

    print("\nRecords per area:")
    print(counts.to_string())

    print("\nExtraction completed successfully.")


if __name__ == "__main__":
    main()
