
import pandas as pd

FILE = (
    "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004.csv"
)

df = pd.read_csv(FILE, low_memory=False)

print("\n========== DATASET OVERVIEW ==========")
print("Rows:", len(df))
print("Columns:", len(df.columns))

print("\n========== COLUMN-WISE MISSING VALUES ==========")

audit = pd.DataFrame({
    "column": df.columns,
    "missing_count": df.isna().sum().values,
    "missing_percentage": (
        df.isna().mean().values * 100
    ).round(2),
    "data_type": df.dtypes.astype(str).values
})

audit = audit.sort_values(
    "missing_percentage",
    ascending=False
)

print(audit.to_string(index=False))

print("\n========== TRAFFIC ACTIVITY ==========")
if "traffic_active" in df.columns:
    print(df["traffic_active"].value_counts(dropna=False))

print("\n========== POLLUTION AVAILABILITY ==========")
if "pollution_data_available" in df.columns:
    print(
        df["pollution_data_available"]
        .value_counts(dropna=False)
    )

print("\n========== AREA-WISE MISSING VALUES ==========")

for area in df["area_name"].dropna().unique():
    subset = df[df["area_name"] == area]

    print(f"\n{area}")
    print("Rows:", len(subset))

    for col in df.columns:
        missing = subset[col].isna().sum()

        if missing > 0:
            percentage = missing / len(subset) * 100
            print(
                f"{col}: {missing} "
                f"({percentage:.2f}%)"
            )

print("\n========== AUDIT COMPLETED ==========")
