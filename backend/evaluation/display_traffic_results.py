
import json
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EVALUATION_DIR = PROJECT_ROOT / "backend" / "evaluation"

METRICS_FILE = EVALUATION_DIR / "traffic_speed_area_metrics.csv"
SUMMARY_FILE = EVALUATION_DIR / "traffic_speed_evaluation_summary.json"

import pandas as pd

# Load evaluation results
areas = pd.read_csv(METRICS_FILE)

with open(SUMMARY_FILE, "r") as file:
    summary = json.load(file)

# Terminal formatting
WIDTH = 76

def line(char="=", width=WIDTH):
    print(char * width)

def heading(title):
    line()
    print(title.center(WIDTH))
    line()

# Main report
print("\n")
heading("GREATER NOIDA URBAN DIGITAL TWIN")
print("          TRAFFIC SPEED PREDICTION - MODEL EVALUATION")
line()

print("\nMODEL INFORMATION")
print("-" * WIDTH)
print("Algorithm          : Random Forest Regressor")
print("Prediction Target  : Next 5-minute road speed")
print("Prediction Horizon : 300 seconds")

# Area-wise performance
heading("AREA-WISE MODEL PERFORMANCE")

print(
    f"{'Study Area':<25}"
    f"{'Records':>10}"
    f"{'MAE':>12}"
    f"{'RMSE':>12}"
    f"{'R2':>10}"
)
line("-")

for _, row in areas.iterrows():
    print(
        f"{row['area_name']:<25}"
        f"{int(row['records']):>10}"
        f"{row['MAE']:>12.2f}"
        f"{row['RMSE']:>12.2f}"
        f"{row['R2']:>10.4f}"
    )

line()

# Overall performance
rf = summary["overall_random_forest"]
baseline = summary["overall_persistence_baseline"]

heading("OVERALL MODEL EVALUATION")

print(f"{'Metric':<25}{'Random Forest':>20}{'Baseline':>20}")
line("-")

for metric in ["MAE", "RMSE", "R2"]:
    print(
        f"{metric:<25}"
        f"{rf[metric]:>20.4f}"
        f"{baseline[metric]:>20.4f}"
    )

line()

# Additional results
heading("PREDICTION ACCURACY")

print(f"Median Absolute Error       : {summary['median_absolute_error']:.4f} km/h")
print(f"Predictions within 5 km/h   : {summary['within_5_kmh_percentage']:.2f}%")
print(f"Predictions within 10 km/h  : {summary['within_10_kmh_percentage']:.2f}%")
print(f"Baseline MAE Improvement    : {summary['baseline_mae_improvement_percentage']:.2f}%")

line()

# Best and most challenging areas
best = areas.loc[areas["MAE"].idxmin()]
challenging = areas.loc[areas["MAE"].idxmax()]

heading("AREA-WISE INSIGHTS")

print(f"Best Performing Area        : {best['area_name']}")
print(f"Highest MAE Area            : {challenging['area_name']}")

line()
print("              EVALUATION REPORT COMPLETED")
line()
print()

import matplotlib.pyplot as plt
import numpy as np

# Prepare data
area_names = areas["area_name"].tolist()
mae_values = areas["MAE"].tolist()
rmse_values = areas["RMSE"].tolist()
r2_values = areas["R2"].tolist()

# Create graphical dashboard
fig, axes = plt.subplots(2, 2, figsize=(15, 10))

fig.suptitle(
    "GREATER NOIDA URBAN DIGITAL TWIN\nTRAFFIC MODEL EVALUATION",
    fontsize=17,
    fontweight="bold"
)

# 1. Area-wise MAE
axes[0, 0].bar(area_names, mae_values)
axes[0, 0].set_title("Area-wise MAE")
axes[0, 0].set_ylabel("MAE (km/h)")
axes[0, 0].tick_params(axis="x", rotation=15)

# 2. Area-wise RMSE
axes[0, 1].bar(area_names, rmse_values)
axes[0, 1].set_title("Area-wise RMSE")
axes[0, 1].set_ylabel("RMSE (km/h)")
axes[0, 1].tick_params(axis="x", rotation=15)

# 3. Area-wise R2
axes[1, 0].bar(area_names, r2_values)
axes[1, 0].set_title("Area-wise R² Score")
axes[1, 0].set_ylabel("R²")
axes[1, 0].set_ylim(0, 1)
axes[1, 0].tick_params(axis="x", rotation=15)

# 4. Random Forest vs Baseline
metrics = ["MAE", "RMSE"]
rf_values = [
    summary["overall_random_forest"]["MAE"],
    summary["overall_random_forest"]["RMSE"]
]
baseline_values = [
    summary["overall_persistence_baseline"]["MAE"],
    summary["overall_persistence_baseline"]["RMSE"]
]

x = np.arange(len(metrics))
width = 0.35

axes[1, 1].bar(x - width/2, rf_values, width, label="Random Forest")
axes[1, 1].bar(x + width/2, baseline_values, width, label="Baseline")
axes[1, 1].set_title("Random Forest vs Persistence Baseline")
axes[1, 1].set_xticks(x)
axes[1, 1].set_xticklabels(metrics)
axes[1, 1].legend()

plt.tight_layout(rect=[0, 0, 1, 0.93])

# Save graphical report
output_file = EVALUATION_DIR / "traffic_model_graphical_report.png"
plt.savefig(output_file, dpi=300, bbox_inches="tight")

print(f"\nGraphical report saved at: {output_file}")

# Display graphical window
plt.show()
