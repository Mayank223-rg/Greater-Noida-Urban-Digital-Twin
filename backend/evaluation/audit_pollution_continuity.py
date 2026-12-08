
import pandas as pd
from pathlib import Path

# Dataset path
PROJECT_ROOT = Path(__file__).resolve().parents[2]

FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "pollution"
    / "greater_noida_pollution_hourly.csv"
)

# Load dataset
df = pd.read_csv(FILE)

df["time"] = (
    pd.to_datetime(df["period_end_local"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

print("\n===== HOURLY CONTINUITY =====")

results = []

for (station, pollutant), group in df.groupby(
    ["station", "pollutant"]
):
    times = group["time"].dropna().sort_values()

    if len(times) == 0:
        continue

    expected = (
        int((times.max() - times.min()).total_seconds() / 3600) + 1
    )

    results.append({
        "station": station,
        "pollutant": pollutant,
        "records": len(times),
        "expected_hours": expected,
        "missing_hours": max(0, expected - len(times)),
        "coverage_pct": round(len(times) / expected * 100, 2)
    })

continuity = pd.DataFrame(results)
print(continuity.to_string(index=False))

print("\n===== VALUE QUALITY =====")

quality = df.groupby(
    ["station", "pollutant"]
)["value"].agg(["count", "min", "median", "max"])

print(quality.to_string())

print("\n===== COVERAGE DISTRIBUTION =====")

coverage = df.groupby("pollutant")[
    "coverage_percent"
].describe().round(2)

print(coverage.to_string())

print("\n===== AUDIT COMPLETED =====")
