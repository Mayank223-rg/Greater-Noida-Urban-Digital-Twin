
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT / "backend" / "data" / "raw" / "real"
    / "pollution" / "greater_noida_pollution_hourly.csv"
)

df = pd.read_csv(FILE)

df["time"] = pd.to_datetime(
    df["period_end_local"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

df["value"] = pd.to_numeric(df["value"], errors="coerce")
df["coverage_percent"] = pd.to_numeric(
    df["coverage_percent"], errors="coerce"
)

print("\n===== POLLUTION TRAINING READINESS =====")

results = []

for (station, pollutant), group in df.groupby(
    ["station", "pollutant"]
):
    group = group.sort_values("time").copy()

    valid = group[
        group["value"].notna()
        & group["time"].notna()
        & (group["coverage_percent"] >= 75)
    ].copy()

    valid["previous_time"] = valid["time"].shift(1)

    consecutive = (
        valid["time"] - valid["previous_time"]
    ) == pd.Timedelta(hours=1)

    results.append({
        "station": station,
        "pollutant": pollutant,
        "original_records": len(group),
        "valid_records": len(valid),
        "removed_records": len(group) - len(valid),
        "consecutive_pairs": int(consecutive.sum())
    })

report = pd.DataFrame(results)

print(report.to_string(index=False))

print("\n===== TOTALS =====")
print("Original records:", len(df))
print("Valid records:", report["valid_records"].sum())
print("Consecutive hourly pairs:", report["consecutive_pairs"].sum())

print("\n===== AUDIT COMPLETED =====")
