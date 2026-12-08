import json
from pathlib import Path

import pandas as pd
import folium
from branca.element import Element

ROOT = Path(__file__).resolve().parents[2]

GEOJSON_FILE = ROOT / "backend/data/processed/roads/greater_noida_study_roads.geojson"
TRAFFIC_FILE = ROOT / "backend/data/processed/traffic_features/greater_noida_hourly_traffic_ml.csv"
OUTPUT_FILE = ROOT / "backend/data/processed/roads/greater_noida_traffic_digital_twin.html"

# Load existing road geometry and hourly traffic data.
with open(GEOJSON_FILE, encoding="utf-8") as f:
    geojson = json.load(f)

traffic = pd.read_csv(TRAFFIC_FILE)

# Build a JSON-friendly lookup. Hour keys are strings so JavaScript can
# retrieve them directly using String(hour).
traffic_lookup = {}

for row in traffic.to_dict("records"):
    road_id = str(row["id"])
    hour = str(int(row["hour"]))

    traffic_lookup.setdefault(road_id, {})[hour] = {
        "active": int(row["traffic_active"]) == 1,
        "speed": None if pd.isna(row["speed_kmh"]) else float(row["speed_kmh"]),
        "density": None if pd.isna(row["density"]) else float(row["density"]),
        "flow": None if pd.isna(row["flow"]) else float(row["flow"]),
        "limit": (
            None
            if pd.isna(row["speed_limit_mps"])
            else float(row["speed_limit_mps"]) * 3.6
        ),
    }

# Attach the hourly values to the corresponding road feature.
for feature in geojson["features"]:
    road_id = str(feature["properties"]["road_edge_id"])
    feature["properties"]["traffic_by_hour"] = traffic_lookup.get(road_id, {})

# Create the map with the working Esri basemap.
m = folium.Map(
    location=[28.51, 77.50],
    zoom_start=12,
    tiles=None,
    control_scale=True,
)

folium.TileLayer(
    tiles=(
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Street_Map/MapServer/tile/{z}/{y}/{x}"
    ),
    attr="Tiles © Esri",
    name="Esri Street Map",
    overlay=False,
    control=True,
).add_to(m)


def traffic_color(data):
    """Return a color based on simulated speed / mapped speed limit."""
    if not data or not data.get("active"):
        return "#808080"

    speed = data.get("speed")
    limit = data.get("limit")

    if speed is None or limit is None or limit <= 0:
        return "#808080"

    ratio = speed / limit

    if ratio >= 0.70:
        return "#16a34a"
    if ratio >= 0.45:
        return "#eab308"
    if ratio >= 0.25:
        return "#ea580c"
    return "#dc2626"


# Initial view is hour 0. The JavaScript slider updates this layer afterwards.
def initial_style(feature):
    data = feature["properties"]["traffic_by_hour"].get("0")
    return {
        "color": traffic_color(data),
        "weight": 2.5,
        "opacity": 0.9,
    }


traffic_layer = folium.GeoJson(
    geojson,
    name="Hourly Traffic Conditions",
    style_function=initial_style,
    smooth_factor=1,
    zoom_on_click=False,
).add_to(m)

layer_name = traffic_layer.get_name()
map_name = m.get_name()

control_html = """
<div id="traffic-control" style="
position:fixed; top:15px; left:60px; z-index:9999;
background:white; padding:14px 18px; border-radius:8px;
box-shadow:0 2px 8px #777; width:290px;
font-family:Arial,sans-serif;">

<div style="font-size:17px;font-weight:bold;margin-bottom:8px;">
Urban Digital Twin
</div>

<div style="font-size:13px;margin-bottom:8px;">
Traffic Simulation Hour:
<strong id="hour-label">00:00</strong>
</div>

<input id="hour-slider" type="range" min="0" max="23"
value="0" step="1" style="width:100%;">

<div style="display:flex;justify-content:space-between;
font-size:11px;margin-top:3px;">
<span>00:00</span><span>23:00</span>
</div>

<div id="traffic-stats" style="font-size:12px;margin-top:10px;">
Initializing traffic data...
</div>

<hr style="margin:10px 0;">

<div style="font-size:12px;line-height:1.8;">
<b>Traffic Legend</b><br>
<span style="color:#16a34a;">●</span> Low congestion<br>
<span style="color:#eab308;">●</span> Moderate congestion<br>
<span style="color:#ea580c;">●</span> High congestion<br>
<span style="color:#dc2626;">●</span> Severe congestion<br>
<span style="color:#808080;">●</span> No simulated traffic / unavailable
</div>
</div>
"""
m.get_root().html.add_child(Element(control_html))

# Run only after the page has loaded and Folium has created the map/layer.
javascript = f"""
window.addEventListener("load", function () {{
    try {{
        var map = {map_name};
        var trafficLayer = {layer_name};

        function styleFor(data) {{
            if (!data || !data.active) {{
                return {{color:"#808080", weight:2.5, opacity:0.75}};
            }}

            var speed = data.speed;
            var limit = data.limit;

            if (speed === null || limit === null || limit <= 0) {{
                return {{color:"#808080", weight:2.5, opacity:0.75}};
            }}

            var ratio = speed / limit;
            var color;

            if (ratio >= 0.70) color = "#16a34a";
            else if (ratio >= 0.45) color = "#eab308";
            else if (ratio >= 0.25) color = "#ea580c";
            else color = "#dc2626";

            return {{color:color, weight:2.5, opacity:0.9}};
        }}

        function updateTraffic(hour) {{
            var active = 0;
            var inactive = 0;
            var counts = {{green:0, yellow:0, orange:0, red:0}};

            trafficLayer.eachLayer(function (layer) {{
                var props = layer.feature.properties;
                var data = props.traffic_by_hour[String(hour)] || {{active:false}};

                layer.setStyle(styleFor(data));

                if (data.active) {{
                    active++;
                    var ratio = (
                        data.speed !== null &&
                        data.limit !== null &&
                        data.limit > 0
                    ) ? data.speed / data.limit : 0;

                    if (ratio >= 0.70) counts.green++;
                    else if (ratio >= 0.45) counts.yellow++;
                    else if (ratio >= 0.25) counts.orange++;
                    else counts.red++;
                }} else {{
                    inactive++;
                }}

                var speed = data.speed == null
                    ? "N/A" : data.speed.toFixed(2) + " km/h";
                var density = data.density == null
                    ? "N/A" : data.density.toFixed(3);
                var flow = data.flow == null
                    ? "N/A" : data.flow.toFixed(2);

                var status = !data.active
                    ? "No simulated traffic"
                    : (data.speed == null ? "Traffic data unavailable" : "Traffic simulated");

                var tooltip =
                    "<b>" + props.area_name + "</b><br>" +
                    "Road ID: " + props.road_edge_id + "<br>" +
                    "Hour: " + String(hour).padStart(2, "0") + ":00<br>" +
                    "Status: " + status + "<br>" +
                    "Speed: " + speed + "<br>" +
                    "Density: " + density + "<br>" +
                    "Flow: " + flow;

                if (layer.getTooltip()) {{
                    layer.setTooltipContent(tooltip);
                }} else {{
                    layer.bindTooltip(tooltip);
                }}
            }});

            document.getElementById("hour-label").textContent =
                String(hour).padStart(2, "0") + ":00";

            document.getElementById("traffic-stats").innerHTML =
                "<b>Active roads:</b> " + active + "<br>" +
                "<b>No simulated traffic:</b> " + inactive + "<br>" +
                "<b>Low:</b> " + counts.green +
                " | <b>Moderate:</b> " + counts.yellow + "<br>" +
                "<b>High:</b> " + counts.orange +
                " | <b>Severe:</b> " + counts.red;
        }}

        var slider = document.getElementById("hour-slider");
        slider.addEventListener("input", function () {{
            updateTraffic(parseInt(this.value, 10));
        }});

        updateTraffic(parseInt(slider.value, 10));
    }} catch (error) {{
        var stats = document.getElementById("traffic-stats");
        if (stats) {{
            stats.textContent = "Traffic display error: " + error.message;
        }}
        console.error("Urban Digital Twin traffic layer error:", error);
    }}
}});
"""

# Folium places this in its script section after map and GeoJSON layer setup.
m.get_root().script.add_child(Element(javascript))

# Fit map to all road geometries.
coordinates = [
    point
    for feature in geojson["features"]
    for point in feature["geometry"]["coordinates"]
]

lons = [point[0] for point in coordinates]
lats = [point[1] for point in coordinates]

m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
m.save(str(OUTPUT_FILE))

print("TRAFFIC DIGITAL TWIN CREATED")
print("Roads:", len(geojson["features"]))
print("Hours available:", traffic["hour"].nunique())
print("Output:", OUTPUT_FILE)
