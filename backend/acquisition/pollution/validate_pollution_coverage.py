
import pandas as pd
from pathlib import Path

# -----------------------------------------
# 1. FILE PATHS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "pollution"
    / "greater_noida_pollution_hourly.csv"
)

OUTPUT_DIR = DATA_FILE.parent

# -----------------------------------------
# 2. TARGET PERIOD
# -----------------------------------------

TIMEZONE = "Asia/Kolkata"

# Each hourly interval ends at 01:00 on
# 1 December 2025, through 00:00 on
# 1 December 2026.

expected_local = pd.date_range(
    start="2025-12-01 01:00:00",
    end="2026-12-01 00:00:00",
    freq="h",
    tz=TIMEZONE
)

EXPECTED_HOURS = len(expected_local)

print("Expected hourly intervals:", EXPECTED_HOURS)

# -----------------------------------------
# 3. LOAD DATA
# -----------------------------------------

df = pd.read_csv(DATA_FILE)

df["period_end_utc"] = pd.to_datetime(
    df["period_end_utc"],
    utc=True
)

df["value"] = pd.to_numeric(
    df["value"],
    errors="coerce"
)

df["period_end_local"] = (
    df["period_end_utc"].dt.tz_convert(TIMEZONE)
)

# -----------------------------------------
# 4. VALIDATE EACH SENSOR
# -----------------------------------------

coverage_reports = []
missing_reports = []

for (station, pollutant), group in df.groupby(
    ["station", "pollutant"]
):

    group = group.sort_values("period_end_utc")

    # Keep only timestamps inside the target period
    observed = group[
        group["period_end_local"].between(
            expected_local[0],
            expected_local[-1]
        )
    ]

    # Remove duplicate timestamps for hourly coverage
    observed = observed.drop_duplicates(
        subset=["period_end_utc"]
    )

    observed_times = pd.DatetimeIndex(
        observed["period_end_local"]
    )

    missing_times = expected_local.difference(
        observed_times
    )

    observed_hours = len(observed_times)

    valid_hours = int(
        observed["value"].notna().sum()
    )

    missing_hours = len(missing_times)

    timestamp_coverage = (
        observed_hours / EXPECTED_HOURS
    ) * 100

    valid_coverage = (
        valid_hours / EXPECTED_HOURS
    ) * 100

    coverage_reports.append({
        "station": station,
        "pollutant": pollutant,
        "expected_hours": EXPECTED_HOURS,
        "observed_hours": observed_hours,
        "valid_hours": valid_hours,
        "missing_hours": missing_hours,
        "timestamp_coverage_percent": round(
            timestamp_coverage, 2
        ),
        "valid_coverage_percent": round(
            valid_coverage, 2
        )
    })

    # Save every missing timestamp
    for timestamp in missing_times:

        missing_reports.append({
            "station": station,
            "pollutant": pollutant,
            "missing_timestamp_local": timestamp
        })


# -----------------------------------------
# 5. SAVE REPORTS
# -----------------------------------------

coverage_df = pd.DataFrame(coverage_reports)

missing_df = pd.DataFrame(missing_reports)

coverage_file = (
    OUTPUT_DIR / "pollution_coverage_report.csv"
)

missing_file = (
    OUTPUT_DIR / "pollution_missing_hours.csv"
)

coverage_df.to_csv(
    coverage_file,
    index=False
)

missing_df.to_csv(
    missing_file,
    index=False
)


# -----------------------------------------
# 6. DISPLAY RESULTS
# -----------------------------------------

print("\nPOLLUTION COVERAGE REPORT")
print("-------------------------")

print(coverage_df.to_string(index=False))

print("\nTOTAL EXPECTED HOURS:", EXPECTED_HOURS)

print("\nREPORTS SAVED:")
print(coverage_file)
print(missing_file)

print("\nVALIDATION COMPLETED")
