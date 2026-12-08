
import json
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "backend" / "data"

OPENAQ_FILE = DATA / "processed/pollution_features/greater_noida_pollution_hourly_20221004.csv"
CPCB_FILE = DATA / "raw/real/pollution/xkdr_greater_noida_hourly_20261011_20261108.csv"
SATELLITE_FILE = DATA / "processed/pollution_features/greater_noida_satellite_pm25_daily_20180801_20260930.csv"
ANAHAD_FILE = DATA / "raw/real/pollution/openaq_anahad_pm25_hourly_20261018_20261108.json"

OUTPUT_DIR = DATA / "processed/pollution_features"
OUTPUT_FILE = OUTPUT_DIR / "greater_noida_pollution_master.csv"

STATIONS = {
    "site_1541": ("Knowledge Park III", "Knowledge Park III"),
    "site_5121": ("Knowledge Park V", "Knowledge Park V"),
    "site_100429": ("Shiv Nadar University", None),
    "site_100434": ("Ghodi Bachheda", None),
    "site_100436": ("Gaur Yamuna City", None),
}

COLUMNS = [
    "timestamp_start", "timestamp_end", "date",
    "area_name", "location_name", "station_id", "sensor_id",
    "parameter", "value", "minimum", "maximum", "sample_count",
    "unit", "source_type", "source_name",
    "temporal_resolution", "spatial_resolution_m", "quality_flag"
]


def main():

    print("\nBUILDING FINAL POLLUTION MASTER DATASET")
    print("=" * 65)

    frames = []

    # 1. HISTORICAL OPENAQ

    print("\nLoading historical OpenAQ...")

    d = pd.read_csv(OPENAQ_FILE)

    openaq = pd.DataFrame({
        "timestamp_start": d["timestamp_start_local"],
        "timestamp_end": d["timestamp_end_local"],
        "date": d["timestamp_start_local"].str[:10],
        "area_name": d["area_name"],
        "location_name": d["area_name"],
        "station_id": pd.NA,
        "sensor_id": d["sensor_id"].astype(str),
        "parameter": d["parameter"].str.upper(),
        "value": d["value"],
        "minimum": pd.NA,
        "maximum": pd.NA,
        "sample_count": pd.NA,
        "unit": d["unit"],
        "source_type": "historical_sensor_measurement",
        "source_name": "OpenAQ",
        "temporal_resolution": "hourly",
        "spatial_resolution_m": pd.NA,
        "quality_flag": "historical_measurement"
    })

    frames.append(openaq)
    print("OpenAQ:", len(openaq))

    # 2. CPCB / XKDR

    print("\nLoading CPCB/XKDR...")

    d = pd.read_csv(CPCB_FILE)

    unknown = set(d["station_id"].unique()) - set(STATIONS)
    if unknown:
        raise ValueError(f"Unknown CPCB stations: {unknown}")

    timestamps = pd.to_datetime(
        d["period_start"]
    ).dt.tz_localize("Asia/Kolkata")

    cpcb = pd.DataFrame({
        "timestamp_start": timestamps.astype(str),
        "timestamp_end": pd.NA,
        "date": timestamps.dt.strftime("%Y-%m-%d"),
        "area_name": d["station_id"].map(lambda x: STATIONS[x][1]),
        "location_name": d["station_id"].map(lambda x: STATIONS[x][0]),
        "station_id": d["station_id"],
        "sensor_id": pd.NA,
        "parameter": d["parameter_name"].str.upper(),
        "value": d["mean"],
        "minimum": d["min"],
        "maximum": d["max"],
        "sample_count": d["n"],
        "unit": d["unit"],
        "source_type": "ground_monitor_measurement",
        "source_name": "CPCB_XKDR",
        "temporal_resolution": "hourly",
        "spatial_resolution_m": pd.NA,
        "quality_flag": "reported_measurement"
    })

    frames.append(cpcb)
    print("CPCB/XKDR:", len(cpcb))

    # 3. CREA SATELLITE

    print("\nLoading CREA satellite estimates...")

    d = pd.read_csv(SATELLITE_FILE)

    satellite = pd.DataFrame({
        "timestamp_start": d["date"],
        "timestamp_end": pd.NA,
        "date": d["date"],
        "area_name": d["area_name"],
        "location_name": d["area_name"],
        "station_id": pd.NA,
        "sensor_id": pd.NA,
        "parameter": "PM2.5",
        "value": d["pm25"],
        "minimum": pd.NA,
        "maximum": pd.NA,
        "sample_count": pd.NA,
        "unit": "ug/m3",
        "source_type": "gridded_estimate",
        "source_name": "CREA_South_Asia_PM2.5",
        "temporal_resolution": "daily",
        "spatial_resolution_m": d["spatial_resolution_m"],
        "quality_flag": d["extreme_value_review_flag"].map({
            True: "extreme_value_review",
            False: "valid_estimate"
        })
    })

    frames.append(satellite)
    print("Satellite:", len(satellite))

    # 4. ANAHAD COMMUNITY SENSOR

    print("\nLoading Anahad community sensor...")

    with open(ANAHAD_FILE, "r", encoding="utf-8-sig") as f:
        records = json.load(f)

    anahad_rows = []

    for r in records:

        period = r["period"]
        summary = r.get("summary", {})
        coverage = r.get("coverage", {})
        flags = r.get("flagInfo", {})

        local_start = period["datetimeFrom"]["local"]
        local_end = period["datetimeTo"]["local"]

        has_flags = flags.get("hasFlags", False)
        coverage_pct = coverage.get("percentCoverage")

        if has_flags:
            quality = "sensor_flagged"
        elif coverage_pct is not None and coverage_pct < 100:
            quality = "partial_coverage"
        else:
            quality = "unflagged_community_measurement"

        anahad_rows.append({
            "timestamp_start": local_start,
            "timestamp_end": local_end,
            "date": local_start[:10],
            "area_name": "Pari Chowk",
            "location_name": "Anahad Foundation community sensor",
            "station_id": pd.NA,
            "sensor_id": "17767473",
            "parameter": "PM2.5",
            "value": r["value"],
            "minimum": summary.get("min"),
            "maximum": summary.get("max"),
            "sample_count": coverage.get("observedCount"),
            "unit": "ug/m3",
            "source_type": "community_sensor_measurement",
            "source_name": "OpenAQ_Anahad",
            "temporal_resolution": "hourly",
            "spatial_resolution_m": pd.NA,
            "quality_flag": quality
        })

    anahad = pd.DataFrame(anahad_rows)

    frames.append(anahad)
    print("Anahad:", len(anahad))

    # 5. COMBINE ALL SOURCES

    print("\nCombining all sources...")

    master = pd.concat(
        frames,
        ignore_index=True
    )

    master["parameter"] = master["parameter"].replace({
        "O3": "OZONE",
        "PM25": "PM2.5"
    })

    master["value"] = pd.to_numeric(
        master["value"], errors="coerce"
    )

    master["unit"] = master["unit"].replace({
        "µg/m³": "ug/m3",
        "Âµg/mÂ³": "ug/m3",
        "μg/m³": "ug/m3"
    })

    master = master[COLUMNS]

    master = master.sort_values(
        ["date", "source_name", "location_name", "parameter"],
        na_position="last"
    ).reset_index(drop=True)

    # 6. VALIDATION

    print("\nFINAL DATASET VALIDATION")
    print("-" * 65)

    print("Total records:", len(master))
    print("Total columns:", len(master.columns))
    print("Unique locations:", master["location_name"].nunique())
    print("Unique pollutants:", master["parameter"].nunique())
    print("Missing values:", master["value"].isna().sum())

    print("\nRECORDS BY SOURCE:")
    print(master.groupby("source_name").size().to_string())

    print("\nRECORDS BY SOURCE TYPE:")
    print(master.groupby("source_type").size().to_string())

    print("\nRECORDS BY TIME RESOLUTION:")
    print(master.groupby("temporal_resolution").size().to_string())

    print("\nRECORDS BY LOCATION:")
    print(master.groupby("location_name").size().to_string())

    print("\nPOLLUTANT DISTRIBUTION:")
    print(master.groupby("parameter").size().to_string())

    if master["value"].isna().any():
        raise ValueError("Missing measurement values detected.")

    if master["source_name"].isna().any():
        raise ValueError("Missing source provenance.")

    if master["date"].isna().any():
        raise ValueError("Missing dates detected.")

    expected = len(openaq) + len(cpcb) + len(satellite) + len(anahad)

    if len(master) != expected:
        raise ValueError("Record count mismatch.")

    # 7. SAVE

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    master.to_csv(OUTPUT_FILE, index=False)

    print("\nOUTPUT FILE:")
    print(OUTPUT_FILE)
    print("FINAL SHAPE:", master.shape)

    print("\nALL FOUR POLLUTION SOURCES INTEGRATED SUCCESSFULLY")


if __name__ == "__main__":
    main()
