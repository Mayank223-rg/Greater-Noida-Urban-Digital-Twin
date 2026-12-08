
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st


# ============================================================
# 1. PROJECT PATHS
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

TRAFFIC_FILE = (
    ROOT / "backend/data/processed/traffic_features/"
    "greater_noida_traffic_ml.csv"
)

UNIFIED_FILE = (
    ROOT / "backend/data/processed/integrated/"
    "greater_noida_unified_dataset_20221004.csv"
)

MODEL_FILE = ROOT / "backend/models/traffic_speed_predictor.joblib"


# ============================================================
# 2. DASHBOARD CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Greater Noida Urban Digital Twin",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)


AREAS = [
    "Knowledge Park III",
    "Knowledge Park V",
    "Pari Chowk",
    "Surajpur",
]

POLLUTANTS = {
    "PM2.5": "pm25",
    "PM10": "pm10",
    "NO2": "no2",
    "O3": "o3",
    "CO": "co",
    "SO2": "so2",
}


# ============================================================
# 3. DATA LOADING
# ============================================================

@st.cache_resource
def load_model():
    return joblib.load(MODEL_FILE)


@st.cache_data
def load_traffic_data():
    columns = [
        "timestamp_seconds",
        "hour",
        "minute",
        "id",
        "area_name",
        "traffic_observed",
        "speed_kmh",
        "flow",
        "density",
        "occupancy",
        "waitingTime",
        "timeLoss",
        "road_length_m",
        "speed_limit_mps",
        "lane_count",
        "distance_from_area_m",
    ]

    return pd.read_csv(TRAFFIC_FILE, usecols=columns)


@st.cache_data
def load_environment_data():
    df = pd.read_csv(UNIFIED_FILE)

    # Environmental values are area-hour values repeated
    # across roads. Keep one row per area and hour.
    df = df.drop_duplicates(
        subset=["area_name", "hour"]
    ).copy()

    return df


# ============================================================
# 4. LOAD APPLICATION DATA
# ============================================================

st.title("Greater Noida Urban Digital Twin")

st.caption(
    "AI-powered urban traffic prediction and environmental "
    "monitoring platform"
)

try:
    artifact = load_model()
    traffic_df = load_traffic_data()
    environment_df = load_environment_data()

except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()


model = artifact["model"]
feature_columns = artifact["feature_columns"]


# ============================================================
# 5. SIDEBAR CONTROLS
# ============================================================

st.sidebar.title("Digital Twin Controls")

selected_area = st.sidebar.selectbox(
    "Select Study Area",
    ["All Areas"] + AREAS,
)

selected_hour = st.sidebar.selectbox(
    "Select Hour",
    list(range(24)),
    index=8,
    format_func=lambda x: f"{x:02d}:00 - {x:02d}:59",
)

selected_minute = st.sidebar.selectbox(
    "Select Five-Minute Interval",
    list(range(0, 60, 5)),
    index=0,
    format_func=lambda x: f"{x:02d} minutes",
)

selected_timestamp = (
    selected_hour * 3600 + selected_minute * 60
)

selected_pollutant = st.sidebar.selectbox(
    "Pollution Parameter",
    list(POLLUTANTS.keys()),
)

st.sidebar.divider()

st.sidebar.info(
    "Traffic predictions use five-minute SUMO simulation "
    "observations. Weather and pollution are displayed "
    "at hourly resolution."
)


# ============================================================
# 6. TRAFFIC PREDICTION
# ============================================================

st.header("Traffic Intelligence")

current = traffic_df[
    (traffic_df["timestamp_seconds"] == selected_timestamp)
    & (traffic_df["traffic_observed"] == 1)
].copy()

if selected_area != "All Areas":
    current = current[
        current["area_name"] == selected_area
    ].copy()


if not current.empty:

    # Model input features
    current["hour"] = selected_hour
    current["minute"] = selected_minute

    X = current[feature_columns].copy()

    # Predict speed in the next five-minute interval
    current["predicted_speed_kmh"] = model.predict(X)

    current["predicted_speed_kmh"] = (
        current["predicted_speed_kmh"].clip(lower=0)
    )

    current["speed_difference_kmh"] = (
        current["predicted_speed_kmh"] - current["speed_kmh"]
    )

    average_current_speed = current["speed_kmh"].mean()
    average_predicted_speed = current["predicted_speed_kmh"].mean()

    total_active_roads = len(current)

    # Traffic indicators
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Active Road Segments",
        f"{total_active_roads:,}",
    )

    col2.metric(
        "Current Average Speed",
        f"{average_current_speed:.2f} km/h",
    )

    col3.metric(
        "Predicted Average Speed",
        f"{average_predicted_speed:.2f} km/h",
        delta=f"{average_predicted_speed - average_current_speed:.2f} km/h",
    )

    col4.metric(
        "Prediction Horizon",
        "5 minutes",
    )

    st.caption(
        f"Simulation interval: {selected_hour:02d}:"
        f"{selected_minute:02d} | "
        "Predicted speed refers to the next five-minute interval."
    )

    # Area-wise traffic summary
    st.subheader("Area-wise Traffic Conditions")

    area_summary = (
        current.groupby("area_name")
        .agg(
            current_speed=("speed_kmh", "mean"),
            predicted_speed=("predicted_speed_kmh", "mean"),
            active_roads=("id", "nunique"),
            average_flow=("flow", "mean"),
        )
        .round(2)
    )

    st.bar_chart(
        area_summary[
            ["current_speed", "predicted_speed"]
        ]
    )

    st.dataframe(
        area_summary,
        use_container_width=True,
    )

    # Road-level predictions
    st.subheader("Road-level Predictions")

    road_output = current[
        [
            "id",
            "area_name",
            "speed_kmh",
            "predicted_speed_kmh",
            "speed_difference_kmh",
            "flow",
            "density",
        ]
    ].copy()

    road_output = road_output.rename(
        columns={
            "id": "Road ID",
            "area_name": "Study Area",
            "speed_kmh": "Current Speed (km/h)",
            "predicted_speed_kmh": "Predicted Speed (km/h)",
            "speed_difference_kmh": "Speed Change (km/h)",
            "flow": "Vehicle Flow",
            "density": "Traffic Density",
        }
    )

    st.dataframe(
        road_output.sort_values(
            "Predicted Speed (km/h)"
        ),
        use_container_width=True,
        hide_index=True,
    )

    csv = road_output.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download Traffic Predictions",
        data=csv,
        file_name="greater_noida_traffic_predictions.csv",
        mime="text/csv",
    )

else:
    st.warning(
        "No active traffic observations are available for "
        "the selected area and five-minute interval. "
        "Try another time or select All Areas."
    )


# ============================================================
# 7. ENVIRONMENTAL MONITORING
# ============================================================

st.divider()
st.header("Environmental Intelligence")

if selected_area == "All Areas":
    environment_area = st.selectbox(
        "Select Area for Environmental Monitoring",
        AREAS,
        key="environment_area",
    )
else:
    environment_area = selected_area


environment = environment_df[
    (environment_df["area_name"] == environment_area)
    & (environment_df["hour"] == selected_hour)
]

if environment.empty:

    st.warning("Environmental data is unavailable for this selection.")

else:

    env = environment.iloc[0]

    # --------------------------------------------------------
    # WEATHER
    # --------------------------------------------------------

    st.subheader("Historical Weather Conditions")

    weather_available = bool(
        env.get("weather_data_available", False)
    )

    if weather_available:

        weather_cols = st.columns(4)

        weather_values = [
            ("Temperature", "temperature_2m", "°C"),
            ("Humidity", "relative_humidity_2m", "%"),
            ("Wind Speed", "wind_speed_10m", "km/h"),
            ("Precipitation", "precipitation", "mm"),
        ]

        for column, (label, field, unit) in zip(
            weather_cols, weather_values
        ):
            value = env.get(field)

            if pd.notna(value):
                column.metric(
                    label,
                    f"{value:.2f} {unit}",
                )
            else:
                column.metric(label, "Unavailable")

        with st.expander("Additional Weather Information"):
            st.write({
                "Dew Point (°C)": env.get("dew_point_2m"),
                "Surface Pressure": env.get("surface_pressure"),
                "Wind Direction": env.get("wind_direction_10m"),
                "Cloud Cover (%)": env.get("cloud_cover"),
                "Boundary Layer Height": env.get(
                    "boundary_layer_height"
                ),
                "Weather Source": env.get("weather_data_source"),
            })

    else:
        st.warning("Historical weather observations unavailable.")


    # --------------------------------------------------------
    # POLLUTION
    # --------------------------------------------------------

    st.divider()
    st.subheader("Air Pollution Monitoring")

    sensor_coverage = bool(
        env.get("pollution_sensor_coverage", False)
    )

    pollution_available = bool(
        env.get("pollution_data_available", False)
    )

    pollutant_column = POLLUTANTS[selected_pollutant]

    pollutant_value = env.get(pollutant_column)

    if sensor_coverage and pollution_available and pd.notna(
        pollutant_value
    ):

        st.success(
            f"Pollution sensor data available for {environment_area}."
        )

        p1, p2 = st.columns(2)

        p1.metric(
            selected_pollutant,
            f"{pollutant_value:.2f}",
        )

        p2.metric(
            "Measurement Unit",
            "Source dataset unit",
        )

        st.caption(
            "Values are historical OpenAQ observations. "
            "Refer to the source dataset for the pollutant-specific "
            "measurement unit."
        )

    elif sensor_coverage:

        st.warning(
            "Sensor coverage is recorded for this area, "
            "but no pollutant observation is available "
            "for the selected hour."
        )

    else:

        st.warning(
            "No selected OpenAQ sensor coverage is available "
            f"for {environment_area}. No pollution value is "
            "fabricated or inferred."
        )

    # All pollutant availability indicators
    st.markdown("**Pollutant availability**")

    pollutant_cols = st.columns(6)

    for column, (label, field) in zip(
        pollutant_cols,
        POLLUTANTS.items(),
    ):

        value = env.get(field)

        available = pd.notna(value)

        column.metric(
            label,
            f"{value:.2f}" if available else "N/A",
        )


# ============================================================
# 8. STUDY AREA OVERVIEW
# ============================================================

st.divider()
st.header("Study Area Overview")

area_columns = st.columns(4)

for column, area in zip(area_columns, AREAS):

    area_data = traffic_df[
        (traffic_df["area_name"] == area)
        & (traffic_df["traffic_observed"] == 1)
    ]

    mean_speed = area_data["speed_kmh"].mean()

    column.metric(
        area,
        f"{mean_speed:.2f} km/h" if pd.notna(mean_speed) else "N/A",
        help="Mean speed across active simulated traffic observations.",
    )


# ============================================================
# 9. MODEL INFORMATION
# ============================================================

st.divider()

with st.expander("Machine Learning Model Information"):

    st.write("**Model:** Random Forest Regressor")

    st.write("**Prediction target:** Next five-minute traffic speed")

    st.write("**Evaluation method:** Road-wise holdout split")

    st.write("**Training roads:** 823")

    st.write("**Testing roads:** 206")

    st.write("**Test MAE:** 8.58 km/h")

    st.write("**Test RMSE:** 11.7881 km/h")

    st.write("**Test R²:** 0.5772")

    st.write(
        "These evaluation metrics come from the held-out "
        "road test set of the synthetic SUMO scenario."
    )


# ============================================================
# 10. FOOTER AND LIMITATIONS
# ============================================================

st.divider()

st.caption(
    "AI-Powered Urban Digital Twin for Predicting Urban "
    "Traffic & Pollution | Greater Noida | Research dataset: "
    "04 October 2022"
)

st.caption(
    "Research limitation: Traffic observations are generated "
    "using SUMO simulation. Weather and pollution observations "
    "are historical data. Pollution sensor coverage is limited "
    "to selected locations. Dashboard outputs should not be "
    "interpreted as live real-world measurements."
)
