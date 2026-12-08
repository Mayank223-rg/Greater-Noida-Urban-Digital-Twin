
import json
from pathlib import Path

import folium

ROOT = Path(__file__).resolve().parents[2]

GEOJSON_FILE = (
    ROOT / "backend/data/processed/roads/"
    "greater_noida_study_roads.geojson"
)

OUTPUT_FILE = (
    ROOT / "backend/data/processed/roads/"
    "greater_noida_digital_twin_map.html"
)

with open(GEOJSON_FILE, encoding="utf-8") as f:
    road_data = json.load(f)

# Create map
m = folium.Map(
    location=[28.51, 77.50],
    zoom_start=12,
    tiles=None,
    control_scale=True
)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles © Esri",
    name="Esri Street Map",
    overlay=False,
    control=True
).add_to(m)
# Distinct colors for the four study areas
area_colors = {
    "Knowledge Park III": "#2563eb",
    "Knowledge Park V": "#16a34a",
    "Pari Chowk": "#dc2626",
    "Surajpur": "#9333ea"
}

# Add roads
for area, color in area_colors.items():

    area_features = [
        feature
        for feature in road_data["features"]
        if feature["properties"]["area_name"] == area
    ]

    if not area_features:
        continue

    area_layer = {
        "type": "FeatureCollection",
        "features": area_features
    }

    folium.GeoJson(
        area_layer,
        name=area,
        style_function=lambda feature, c=color: {
            "color": c,
            "weight": 2,
            "opacity": 0.75
        },
        tooltip=folium.GeoJsonTooltip(
            fields=[
                "area_name",
                "road_edge_id",
                "road_length_m",
                "speed_limit_mps",
                "lane_count"
            ],
            aliases=[
                "Study Area:",
                "Road ID:",
                "Road Length (m):",
                "Speed Limit (m/s):",
                "Lanes:"
            ]
        )
    ).add_to(m)

# Layer controls
folium.LayerControl(collapsed=False).add_to(m)

# Fit map to road network
all_coordinates = [
    coordinate
    for feature in road_data["features"]
    for coordinate in feature["geometry"]["coordinates"]
]

lons = [point[0] for point in all_coordinates]
lats = [point[1] for point in all_coordinates]

m.fit_bounds([
    [min(lats), min(lons)],
    [max(lats), max(lons)]
])

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
m.save(str(OUTPUT_FILE))

print("DIGITAL TWIN BASE MAP CREATED")
print("Roads:", len(road_data["features"]))
print("Study areas:", len(area_colors))
print("Output:", OUTPUT_FILE)
