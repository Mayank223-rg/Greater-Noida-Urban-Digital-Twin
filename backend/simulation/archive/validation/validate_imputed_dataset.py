
import pandas as pd
import numpy as np

FILE = (
    "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004_imputed.csv"
)

df = pd.read_csv(FILE, low_memory=False)

traffic_cols = [
    "speed", "speed_kmh", "density", "occupancy",
    "flow", "waitingTime", "timeLoss", "traveltime"
]

pollution_cols = ["co", "no2", "o3", "pm10", "pm25", "so2"]

print("\n========== FINAL DATASET VALIDATION ==========")

# 1. Dataset structure
print("\n1. DATASET STRUCTURE")
print("Rows:", len(df))
print("Columns:", len(df.columns))
print("Unique roads:", df["id"].nunique())
print("Study areas:", df["area_name"].nunique())
print("Unique hours:", df["hour"].nunique())

# 2. Traffic validation
print("\n2. TRAFFIC VALIDATION")

inactive = df["traffic_active"].eq(0)
active = df["traffic_active"].eq(1)

for col in traffic_cols:
    if col not in df.columns:
        continue

    inactive_missing = df.loc[inactive, col].isna().sum()
    active_missing = df.loc[active, col].isna().sum()
    inactive_nonzero = (df.loc[inactive, col].fillna(0) != 0).sum()

    print(f"\n{col}")
    print("Inactive missing:", inactive_missing)
    print("Active missing:", active_missing)
    print("Inactive nonzero:", inactive_nonzero)

# 3. Pollution validation
print("\n3. POLLUTION VALIDATION")

for col in pollution_cols:
    flag = col + "_was_imputed"

    print(f"\n{col}")
    print("Available values:", df[col].notna().sum())
    print("Remaining missing:", df[col].isna().sum())

    if flag in df.columns:
        print("Imputed rows:", df[flag].sum())

# 4. Area-wise pollution availability
print("\n4. AREA-WISE POLLUTION COVERAGE")

for area, group in df.groupby("area_name"):
    print(f"\n{area}")

    for col in pollution_cols:
        print(
            f"{col}: "
            f"{group[col].notna().sum()} available, "
            f"{group[col].isna().sum()} missing"
        )

# 5. Invalid values
print("\n5. INVALID VALUE CHECK")

for col in traffic_cols + pollution_cols:
    if col in df.columns:
        negative = (df[col].dropna() < 0).sum()
        print(f"{col} negative values: {negative}")

# 6. Imputation flag consistency
print("\n6. IMPUTATION FLAG CONSISTENCY")

for col in pollution_cols:
    flag = col + "_was_imputed"

    if flag in df.columns:
        invalid_flags = (
            df[flag].astype(bool) & df[col].isna()
        ).sum()

        print(f"{col}: imputed but still missing = {invalid_flags}")

# 7. Duplicate checks
print("\n7. DUPLICATE CHECK")

print(
    "Duplicate road-hour records:",
    df.duplicated(subset=["id", "hour"]).sum()
)

# 8. Completely empty columns
print("\n8. COMPLETELY EMPTY COLUMNS")

empty_cols = df.columns[df.isna().all()].tolist()
print(empty_cols if empty_cols else "None")

print("\n========== VALIDATION COMPLETED ==========")
