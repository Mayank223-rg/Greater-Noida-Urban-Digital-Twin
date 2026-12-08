import joblib
import pandas as pd
from fastapi import Query
from pathlib import Path
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

PROCESSED_DIR = BACKEND_DIR / "data" / "processed"
ROADS_DIR = PROCESSED_DIR / "roads"

ROADS_GEOJSON_FILE = (
    ROADS_DIR / "greater_noida_study_roads.geojson"
)

DIGITAL_TWIN_MAP_FILE = (
    ROADS_DIR / "greater_noida_digital_twin_map.html"
)
TRAFFIC_HOURLY_FILE = (
    PROCESSED_DIR
    / "traffic_features"
    / "greater_noida_hourly_traffic_ml.csv"
)
TRAFFIC_5MIN_FILE = (
    PROCESSED_DIR
    / "traffic_features"
    / "greater_noida_traffic_ml.csv"
)

TRAFFIC_SPEED_MODEL_FILE = (
    BACKEND_DIR
    / "models"
    / "traffic_speed_predictor.joblib"
)
EVALUATION_FILE = (
    PROCESSED_DIR
    / "rl_evaluation"
    / "multi_seed_validation_summary.json"
)

TRAINING_FILE = (
    PROCESSED_DIR
    / "rl_training"
    / "ppo_10000_training_summary.json"
)

MODEL_FILE = (
    BACKEND_DIR
    / "models"
    / "ppo"
    / "ppo_greater_noida_10000.zip"
)




# --------------------------------------------------
# POLLUTION DATA AND MODEL PATHS
# --------------------------------------------------

POLLUTION_DIR = PROCESSED_DIR / "pollution"
POLLUTION_CLEAN_FILE = (
    POLLUTION_DIR / "greater_noida_pollution_hourly_clean.csv"
)
POLLUTION_MODEL_OUTPUT_DIR = POLLUTION_DIR / "model_outputs"
POLLUTION_PREDICTIONS_FILE = (
    POLLUTION_MODEL_OUTPUT_DIR / "pollution_predictions.csv"
)
POLLUTION_METRICS_FILE = (
    POLLUTION_MODEL_OUTPUT_DIR / "pollution_model_metrics.json"
)
POLLUTION_PM25_MODEL_FILE = (
    POLLUTION_MODEL_OUTPUT_DIR / "PM25_random_forest.joblib"
)
POLLUTION_PM10_MODEL_FILE = (
    POLLUTION_MODEL_OUTPUT_DIR / "PM10_random_forest.joblib"
)


# --------------------------------------------------
# APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Greater Noida Urban Digital Twin API",
    description="Backend API for traffic monitoring, prediction and reinforcement learning.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# JSON READER
# --------------------------------------------------

def read_json_file(file_path: Path):
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Data file not found: {file_path.name}"
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError) as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read {file_path.name}: {str(error)}"
        )


# --------------------------------------------------
# BASIC ENDPOINTS
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "project": "Greater Noida Urban Digital Twin",
        "status": "running",
        "message": "Backend API is operational"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "urban-digital-twin-api"
    }


# --------------------------------------------------
# PPO EVALUATION
# --------------------------------------------------

@app.get("/api/rl/evaluation")
def get_rl_evaluation():
    return read_json_file(EVALUATION_FILE)


# --------------------------------------------------
# PPO TRAINING STATUS
# --------------------------------------------------

@app.get("/api/rl/status")
def get_rl_status():
    training = read_json_file(TRAINING_FILE)

    return {
        "training_status": training.get("status"),
        "algorithm": training.get("algorithm"),
        "policy": training.get("policy"),
        "seed": training.get("seed"),
        "requested_timesteps": training.get("requested_timesteps"),
        "actual_timesteps": training.get("actual_timesteps"),
        "episode_horizon_seconds": training.get(
            "episode_horizon_seconds"
        ),
        "training_time_seconds": training.get(
            "wall_clock_training_seconds"
        ),
        "model_available": MODEL_FILE.exists(),
        "model_path": str(MODEL_FILE)
    }


# --------------------------------------------------
# DASHBOARD SUMMARY
# --------------------------------------------------

@app.get("/api/dashboard/summary")
def get_dashboard_summary():

    evaluation = read_json_file(EVALUATION_FILE)
    training = read_json_file(TRAINING_FILE)

    reductions = evaluation["aggregate_percentage_reductions"]
    queue = reductions["queue_reduction_percent"]
    waiting = reductions["waiting_reduction_percent"]

    paired_results = evaluation["paired_results"]

    return {
        "project": "Greater Noida Urban Digital Twin",

        "evaluation": {
            "status": evaluation.get("status"),
            "number_of_seeds": len(evaluation.get("seeds", [])),
            "seeds": evaluation.get("seeds"),
            "episode_horizon_seconds": evaluation.get(
                "episode_horizon_seconds"
            ),
            "queue_reduction_percent": queue["mean"],
            "queue_reduction_std": queue["sample_standard_deviation"],
            "waiting_reduction_percent": waiting["mean"],
            "waiting_reduction_std": waiting["sample_standard_deviation"],
            "average_fixed_crossings": sum(
                item["fixed_crossings"] for item in paired_results
            ) / len(paired_results),
            "average_ppo_crossings": sum(
                item["ppo_crossings"] for item in paired_results
            ) / len(paired_results)
        },

        "training": {
            "status": training.get("status"),
            "algorithm": training.get("algorithm"),
            "actual_timesteps": training.get("actual_timesteps"),
            "training_time_seconds": training.get(
                "wall_clock_training_seconds"
            ),
            "model_available": MODEL_FILE.exists()
        },

        "evaluation_limitation": evaluation.get("interpretation")
    }
# --------------------------------------------------
# DIGITAL TWIN MAP
# --------------------------------------------------

@app.get("/api/map/roads")
def get_map_roads():
    """
    Returns the actual Greater Noida road network as GeoJSON.
    """

    if not ROADS_GEOJSON_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Road network GeoJSON file not found"
        )

    try:
        with ROADS_GEOJSON_FILE.open("r", encoding="utf-8") as file:
            geojson_data = json.load(file)

        if geojson_data.get("type") != "FeatureCollection":
            raise HTTPException(
                status_code=500,
                detail="Invalid GeoJSON: expected FeatureCollection"
            )

        return geojson_data

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Road network GeoJSON contains invalid JSON"
        )


@app.get("/api/map/html")
@app.get("/api/map/html", response_class=HTMLResponse)
def get_digital_twin_map():
    """
    Displays the existing Folium/Leaflet interactive map.
    """

    if not DIGITAL_TWIN_MAP_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Digital Twin HTML map not found"
        )

    try:
        html_content = DIGITAL_TWIN_MAP_FILE.read_text(
            encoding="utf-8"
        )

        return HTMLResponse(
            content=html_content,
            status_code=200
        )

    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read map: {str(error)}"
        )
    # --------------------------------------------------
# HOURLY SIMULATED TRAFFIC MAP DATA
# --------------------------------------------------


@app.get("/api/map/traffic")
def get_hourly_map_traffic(
    hour: int = Query(default=8, ge=0, le=23),
    area: str | None = None
):
    """
    Returns filtered road geometry with hourly SUMO traffic data
    and density-based traffic intensity classification.
    """

    if not ROADS_GEOJSON_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Road network GeoJSON not found"
        )

    if not TRAFFIC_HOURLY_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Hourly traffic dataset not found"
        )

    try:
        with ROADS_GEOJSON_FILE.open(
            "r", encoding="utf-8"
        ) as file:
            geojson = json.load(file)

        traffic = pd.read_csv(TRAFFIC_HOURLY_FILE)

        # Filter by selected hour
        traffic["hour"] = pd.to_numeric(
            traffic["hour"], errors="coerce"
        )
        traffic = traffic[traffic["hour"] == hour]

        # Filter both roads and traffic by selected area
        features = geojson["features"]

        if area:
            selected_area = area.strip().casefold()

            features = [
                feature for feature in features
                if str(
                    feature["properties"].get("area_name", "")
                ).strip().casefold() == selected_area
            ]

            traffic = traffic[
                traffic["area_name"]
                .astype(str)
                .str.strip()
                .str.casefold() == selected_area
            ]

        # Create road ID lookup
        traffic["id"] = traffic["id"].astype(str)

        traffic_by_id = {
            row["id"]: row
            for _, row in traffic.iterrows()
        }

        matched = 0
        active = 0
        inactive = 0

        # Attach traffic data and classify each road
        for feature in features:
            properties = feature["properties"]
            road_id = str(properties["road_edge_id"])

            record = traffic_by_id.get(road_id)

            if record is None:
                properties["traffic_status"] = "no_record"
                properties["traffic_active"] = None
                properties["traffic_intensity"] = "no_traffic"

                for column in [
                    "speed_kmh",
                    "density",
                    "flow",
                    "waitingTime",
                    "occupancy",
                    "jamLengthInMeters"
                ]:
                    properties[column] = None

                properties["hour"] = hour
                continue

            matched += 1

            is_active = int(record["traffic_active"]) == 1

            properties["traffic_status"] = (
                "active" if is_active else "inactive"
            )
            properties["traffic_active"] = int(
                record["traffic_active"]
            )

            for column in [
                "speed_kmh",
                "density",
                "flow",
                "waitingTime",
                "occupancy",
                "jamLengthInMeters"
            ]:
                value = record.get(column)

                properties[column] = (
                    float(value)
                    if pd.notna(value)
                    else None
                )

            properties["hour"] = hour

            # Density-based traffic intensity
            density = properties["density"]

            if not is_active:
                properties["traffic_intensity"] = "no_traffic"
                inactive += 1

            elif density is None:
                properties["traffic_intensity"] = "unknown"
                active += 1

            elif density < 0.21:
                properties["traffic_intensity"] = "low"
                active += 1

            elif density <= 0.32:
                properties["traffic_intensity"] = "moderate"
                active += 1

            else:
                properties["traffic_intensity"] = "high"
                active += 1

        return {
            "type": "FeatureCollection",
            "hour": hour,
            "area": area or "All study areas",
            "total_roads": len(features),
            "matched_roads": matched,
            "active_roads": active,
            "inactive_roads": inactive,
            "features": features
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to generate traffic map data: "
                f"{str(error)}"
            )
        )

@app.get("/api/map/traffic/daily-summary")
def get_daily_traffic_summary(
    area: str | None = None
):
    """
    Returns 24-hour traffic intensity statistics
    for all study areas or one selected area.
    """

    if not TRAFFIC_HOURLY_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Hourly traffic dataset not found"
        )

    try:
        traffic = pd.read_csv(TRAFFIC_HOURLY_FILE)

        # Filter by selected area
        if area:
            selected_area = area.strip().casefold()

            traffic = traffic[
                traffic["area_name"]
                .astype(str)
                .str.strip()
                .str.casefold() == selected_area
            ]

        traffic["hour"] = pd.to_numeric(
            traffic["hour"], errors="coerce"
        )

        traffic["traffic_active"] = pd.to_numeric(
            traffic["traffic_active"], errors="coerce"
        )

        traffic["density"] = pd.to_numeric(
            traffic["density"], errors="coerce"
        )

        hourly_summary = []

        for hour in range(24):
            records = traffic[traffic["hour"] == hour]

            active_records = records[
                records["traffic_active"] == 1
            ]

            inactive_records = records[
                records["traffic_active"] == 0
            ]

            density = active_records["density"]

            low = int((density < 0.21).sum())

            moderate = int(
                ((density >= 0.21) & (density <= 0.32)).sum()
            )

            high = int((density > 0.32).sum())

            unknown = int(density.isna().sum())

            hourly_summary.append({
                "hour": hour,
                "total_roads": int(len(records)),
                "active_roads": int(len(active_records)),
                "inactive_roads": int(len(inactive_records)),
                "low": low,
                "moderate": moderate,
                "high": high,
                "unknown": unknown,
                "average_density": (
                    round(float(density.mean()), 4)
                    if density.notna().any()
                    else None
                )
            })

        return {
            "area": area or "All Areas",
            "hours": hourly_summary
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to generate daily traffic summary: {str(error)}"
        )

@app.get("/api/map/traffic/predictions")
def get_traffic_predictions(
    hour: int = Query(default=8, ge=0, le=23),
    minute: int = Query(default=0, ge=0, le=55),
    area: str | None = None
):
    """
    Predicts road speed 5 minutes ahead using the trained
    Random Forest model and five-minute traffic records.
    """

    if minute % 5 != 0:
        raise HTTPException(
            status_code=400,
            detail="Minute must be a multiple of 5."
        )

    if not TRAFFIC_5MIN_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Five-minute traffic dataset not found."
        )

    if not TRAFFIC_SPEED_MODEL_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Traffic speed prediction model not found."
        )

    if not ROADS_GEOJSON_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Road network GeoJSON not found."
        )

    try:
        # Load saved model package
        model_package = joblib.load(TRAFFIC_SPEED_MODEL_FILE)

        prediction_model = model_package["model"]
        feature_columns = model_package["feature_columns"]

        # Load five-minute traffic records
        traffic = pd.read_csv(TRAFFIC_5MIN_FILE)

        # Select requested simulation timestamp
        timestamp_seconds = hour * 3600 + minute * 60

        traffic["timestamp_seconds"] = pd.to_numeric(
            traffic["timestamp_seconds"],
            errors="coerce"
        )

        traffic = traffic[
            traffic["timestamp_seconds"] == timestamp_seconds
        ].copy()

        # Keep only roads with observed traffic
        traffic["traffic_observed"] = pd.to_numeric(
            traffic["traffic_observed"],
            errors="coerce"
        )

        traffic = traffic[
            traffic["traffic_observed"] == 1
        ].copy()

        # Filter selected area
        if area:
            selected_area = area.strip().casefold()

            traffic = traffic[
                traffic["area_name"]
                .astype(str)
                .str.strip()
                .str.casefold() == selected_area
            ].copy()

        # Ensure all model inputs are available
        traffic = traffic.dropna(
            subset=feature_columns
        ).copy()

        # Build model input in the exact training order
        model_input = traffic[feature_columns].copy()

        # Generate five-minute-ahead speed predictions
        predictions = prediction_model.predict(model_input)

        traffic["predicted_speed_kmh"] = predictions

        # Load road geometry
        with ROADS_GEOJSON_FILE.open(
            "r", encoding="utf-8"
        ) as file:
            geojson = json.load(file)

        # Filter map roads by area
        features = geojson["features"]

        if area:
            selected_area = area.strip().casefold()

            features = [
                feature for feature in features
                if str(
                    feature["properties"].get("area_name", "")
                ).strip().casefold() == selected_area
            ]

        # Match model predictions to road IDs
        prediction_by_id = {
            str(row["id"]): row
            for _, row in traffic.iterrows()
        }

        predicted_roads = 0

        for feature in features:
            properties = feature["properties"]

            road_id = str(properties["road_edge_id"])
            record = prediction_by_id.get(road_id)

            if record is None:
                properties["prediction_status"] = (
                    "no_observed_traffic"
                )
                properties["predicted_speed_kmh"] = None
                properties["prediction_horizon_seconds"] = 300

                continue

            properties["prediction_status"] = "predicted"

            properties["current_speed_kmh"] = float(
                record["speed_kmh"]
            )

            properties["predicted_speed_kmh"] = round(
                float(record["predicted_speed_kmh"]), 2
            )

            properties["prediction_horizon_seconds"] = 300

            predicted_roads += 1

        return {
            "type": "FeatureCollection",
            "area": area or "All study areas",
            "simulation_time": {
                "hour": hour,
                "minute": minute,
                "timestamp_seconds": timestamp_seconds
            },
            "prediction_horizon_seconds": 300,
            "prediction_target": "next_speed_kmh",
            "model": model_package["model_name"],
            "total_roads": len(features),
            "predicted_roads": predicted_roads,
            "roads_without_prediction": (
                len(features) - predicted_roads
            ),
            "features": features
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to generate traffic predictions: "
                f"{str(error)}"
            )
        )

# --------------------------------------------------
# POLLUTION API
# --------------------------------------------------

POLLUTION_TARGETS = {
    "PM2.5": "PM25",
    "PM10": "PM10",
}


def _read_pollution_csv(file_path: Path) -> pd.DataFrame:
    """Read a pollution CSV and return a clear API error if unavailable."""
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Pollution data file not found: {file_path.name}"
        )

    try:
        return pd.read_csv(file_path)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read {file_path.name}: {str(error)}"
        )


def _json_records(frame: pd.DataFrame) -> list:
    """Convert DataFrame rows to JSON-safe dictionaries."""
    clean = frame.astype(object).where(pd.notna(frame), None)
    return clean.to_dict(orient="records")


@app.get("/api/pollution/metrics")
def get_pollution_metrics():
    """Return saved PM2.5 and PM10 model evaluation metrics."""
    return read_json_file(POLLUTION_METRICS_FILE)


@app.get("/api/pollution/predictions")
def get_pollution_predictions(
    station_id: str | None = None,
    pollutant: str = Query(default="PM2.5", pattern="^(PM2\\.5|PM10)$"),
    limit: int = Query(default=500, ge=1, le=5000)
):
    """Return held-out actual-versus-predicted test observations."""
    frame = _read_pollution_csv(POLLUTION_PREDICTIONS_FILE)
    frame = frame[frame["target"] == pollutant]

    if station_id:
        frame = frame[frame["station_id"].astype(str) == station_id]

    frame = frame.sort_values("target_time").tail(limit)
    return {
        "pollutant": pollutant,
        "station_id": station_id,
        "count": int(len(frame)),
        "records": _json_records(frame)
    }


@app.get("/api/pollution/observations")
def get_pollution_observations(
    station_id: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000)
):
    """Return cleaned hourly pollution observations."""
    frame = _read_pollution_csv(POLLUTION_CLEAN_FILE)

    if station_id:
        frame = frame[frame["station_id"].astype(str) == station_id]

    frame = frame.sort_values("period_start").tail(limit)
    return {
        "count": int(len(frame)),
        "records": _json_records(frame)
    }


@app.get("/api/pollution/stations")
def get_pollution_stations():
    """
    Return latest readings for each station.

    Coordinates are intentionally null until verified station metadata
    is added; the frontend must not place markers at guessed locations.
    """
    frame = _read_pollution_csv(POLLUTION_CLEAN_FILE)
    frame["period_start"] = pd.to_datetime(
        frame["period_start"], errors="coerce"
    )
    frame = frame.sort_values("period_start")

    stations = []
    for station_id, group in frame.groupby("station_id"):
        latest = group.iloc[-1]
        stations.append({
            "station_id": str(station_id),
            "period_start": (
                latest["period_start"].isoformat()
                if pd.notna(latest["period_start"]) else None
            ),
            "latitude": None,
            "longitude": None,
            "location_verified": False,
            "latest_readings": {
                pollutant: (
                    float(latest[pollutant])
                    if pollutant in latest and pd.notna(latest[pollutant])
                    else None
                )
                for pollutant in [
                    "PM2.5", "PM10", "NO2", "SO2", "CO", "Ozone", "NH3"
                ]
            }
        })

    return {"count": len(stations), "stations": stations}


@app.get("/api/pollution/forecast")
def get_pollution_forecast():
    """
    Generate recursive PM2.5 and PM10 forecasts at 1, 6, 12 and 24 hours.

    The saved Random Forest models were trained for a one-hour-ahead target.
    Longer horizons are generated recursively by feeding each prediction into
    the next step. Non-pollutant covariates are held at their latest observed
    values, while calendar features advance hourly. These longer horizons are
    experimental and should be validated with a dedicated multi-horizon model.
    """
    frame = _read_pollution_csv(POLLUTION_CLEAN_FILE)
    frame["period_start"] = pd.to_datetime(
        frame["period_start"], errors="coerce"
    )
    frame = frame.sort_values("period_start")

    model_files = {
        "PM2.5": POLLUTION_PM25_MODEL_FILE,
        "PM10": POLLUTION_PM10_MODEL_FILE,
    }

    packages = {}
    for pollutant, model_file in model_files.items():
        if not model_file.exists():
            raise HTTPException(
                status_code=404,
                detail=f"{pollutant} prediction model not found: {model_file.name}"
            )
        try:
            packages[pollutant] = joblib.load(model_file)
        except Exception as error:
            raise HTTPException(
                status_code=500,
                detail=f"Unable to load {pollutant} model: {str(error)}"
            )

    requested_horizons = [1, 6, 12, 24]
    station_forecasts = []

    for station_id, group in frame.groupby("station_id"):
        valid_group = group.dropna(subset=["period_start"])
        if valid_group.empty:
            continue

        latest = valid_group.iloc[-1]
        last_timestamp = latest["period_start"]
        base_hour = last_timestamp.hour
        base_day = last_timestamp.dayofweek

        # Start with the latest observed feature values.
        rolling_values = {
            "AT": latest.get("AT"),
            "RH": latest.get("RH"),
            "WS": latest.get("WS"),
            "Benzene": latest.get("Benzene"),
            "CO": latest.get("CO"),
            "NH3": latest.get("NH3"),
            "NO": latest.get("NO"),
            "NO2": latest.get("NO2"),
            "NOx": latest.get("NOx"),
            "Ozone": latest.get("Ozone"),
            "SO2": latest.get("SO2"),
            "Toluene": latest.get("Toluene"),
            "WD": latest.get("WD"),
            "PM2.5": latest.get("PM2.5"),
            "PM10": latest.get("PM10"),
        }

        station_forecast = {
            "station_id": str(station_id),
            "last_observation_time": last_timestamp.isoformat(),
            "forecasts": {},
            "forecasts_by_horizon": {},
        }

        # Store the one-hour model output and recursively advance to 24 hours.
        horizon_results = {}
        for step in range(1, max(requested_horizons) + 1):
            forecast_time = last_timestamp + pd.Timedelta(hours=step)
            forecast_hour = forecast_time.hour
            forecast_day = forecast_time.dayofweek

            step_values = dict(rolling_values)
            step_values.update({
                "hour_sin": float(__import__("math").sin(2 * __import__("math").pi * forecast_hour / 24)),
                "hour_cos": float(__import__("math").cos(2 * __import__("math").pi * forecast_hour / 24)),
                "day_sin": float(__import__("math").sin(2 * __import__("math").pi * forecast_day / 7)),
                "day_cos": float(__import__("math").cos(2 * __import__("math").pi * forecast_day / 7)),
            })

            step_predictions = {}
            for pollutant, package in packages.items():
                feature_columns = package["features"]
                model_values = {column: 0 for column in feature_columns}
                model_values.update({
                    key: value for key, value in step_values.items()
                    if key in model_values and value is not None and pd.notna(value)
                })

                station_column = f"station_{station_id}"
                if station_column in model_values:
                    model_values[station_column] = 1

                model_input = pd.DataFrame(
                    [[model_values[column] for column in feature_columns]],
                    columns=feature_columns
                )

                try:
                    prediction = float(
                        package["pipeline"].predict(model_input)[0]
                    )
                except Exception as error:
                    raise HTTPException(
                        status_code=500,
                        detail=(
                            f"Unable to generate {pollutant} forecast "
                            f"for {station_id} at +{step}h: {str(error)}"
                        )
                    )

                step_predictions[pollutant] = round(max(0.0, prediction), 3)

            # Feed both predicted particulate values into the next recursive step.
            rolling_values["PM2.5"] = step_predictions["PM2.5"]
            rolling_values["PM10"] = step_predictions["PM10"]

            if step in requested_horizons:
                horizon_results[str(step)] = {
                    "forecast_time": forecast_time.isoformat(),
                    "forecasts": step_predictions,
                }

        station_forecast["forecasts"] = horizon_results["1"]["forecasts"]
        station_forecast["forecast_time"] = horizon_results["1"]["forecast_time"]
        station_forecast["forecasts_by_horizon"] = {
            f"{hour}_hour": horizon_results[str(hour)]
            for hour in requested_horizons
        }
        station_forecasts.append(station_forecast)

    return {
        "forecast_horizon": "1, 6, 12 and 24 hours",
        "available_horizons_hours": requested_horizons,
        "model": "RandomForestRegressor (recursive one-hour model)",
        "forecast_method": "recursive",
        "methodology_note": (
            "The 6-, 12- and 24-hour values are recursive estimates from "
            "one-hour-ahead models. Latest non-pollutant covariates are held "
            "constant. Validate with dedicated multi-horizon models before "
            "treating these estimates as operational forecasts."
        ),
        "stations": station_forecasts,
    }
