
import xml.etree.ElementTree as ET
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "backend/data/processed/simulation/tripinfo.xml"
)

print("\nSUMO VEHICLE SPEED FACTOR ANALYSIS")
print("----------------------------------")

records = []

for event, vehicle in ET.iterparse(FILE, events=("end",)):

    if vehicle.tag == "tripinfo":

        records.append({
            "vehicle_id": vehicle.get("id"),
            "speed_factor": float(
                vehicle.get("speedFactor", 1)
            ),
            "depart_speed": float(
                vehicle.get("departSpeed", 0)
            ),
            "average_speed_kmh": (
                float(vehicle.get("routeLength", 0))
                / max(float(vehicle.get("duration", 0)), 0.001)
                * 3.6
            ),
            "duration": float(
                vehicle.get("duration", 0)
            ),
            "time_loss": float(
                vehicle.get("timeLoss", 0)
            )
        })

        vehicle.clear()

df = pd.DataFrame(records)

print("\nCOMPLETED VEHICLES:", len(df))

print("\nSPEED FACTOR STATISTICS")

print(
    df["speed_factor"]
    .describe()
    .round(3)
    .to_string()
)

print("\nAVERAGE SPEED BY SPEED FACTOR")

df["speed_factor_group"] = pd.cut(
    df["speed_factor"],
    bins=[0, 0.90, 1.00, 1.10, 1.20, 2.0],
    labels=[
        "Below 0.90",
        "0.90–1.00",
        "1.00–1.10",
        "1.10–1.20",
        "Above 1.20"
    ]
)

print(
    df.groupby(
        "speed_factor_group",
        observed=False
    ).agg(
        vehicles=("vehicle_id", "count"),
        average_speed=("average_speed_kmh", "mean"),
        average_time_loss=("time_loss", "mean")
    ).round(2).to_string()
)

print("\nVEHICLE SPEED FACTOR ANALYSIS COMPLETED")
