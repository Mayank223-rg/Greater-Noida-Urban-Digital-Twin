# Greater Noida Urban Digital Twin

An AI-driven urban digital twin prototype for traffic simulation, traffic prediction, air-quality monitoring, pollution forecasting, and reinforcement-learning-based traffic signal optimization across selected areas of Greater Noida, Uttar Pradesh, India.

> **Project status:** Research prototype. Traffic-control results are simulation-based, and pollution monitoring currently covers two selected stations over a limited historical period. This is not a live city-wide traffic-control deployment.

## Overview

The project brings together five capabilities:

1. **Road-network and traffic simulation** using SUMO.
2. **Traffic data processing and prediction** using machine-learning models.
3. **Air-quality data integration** for available monitoring stations.
4. **PM2.5 and PM10 forecasting** with Random Forest models and baseline comparison.
5. **PPO-based traffic-signal optimization**, evaluated in simulation.

A React dashboard presents traffic and air-quality information through a unified interface, while a FastAPI backend exposes data and prediction endpoints.

## Study areas

- Knowledge Park III
- Knowledge Park V
- Pari Chowk
- Surajpur

The processed traffic dataset contains **96,576 hourly records** and **4,024 unique road-segment identifiers** across the four study areas.

The pollution dataset currently contains observations from two selected stations:

| Station ID | Assigned study area |
|---|---|
| `site_1541` | Knowledge Park III |
| `site_5121` | Knowledge Park V |

Pollution values are not inferred for Pari Chowk or Surajpur where station coverage has not been established. Map markers representing study-area centres are approximate locations, not verified sensor coordinates.

## System architecture

```text
Road network data ─────┐
SUMO traffic simulation ├──> Data processing ──> Traffic prediction
Weather observations ──┤
Pollution observations ┘                       ├──> Pollution forecasting
                                               ├──> PPO signal-control
                                               │    simulation evaluation
                                               └──> FastAPI backend
                                                        |
                                                        v
                                                React dashboard
```

## Technology stack

| Component | Technologies |
|---|---|
| Backend API | Python, FastAPI, Uvicorn |
| Traffic simulation | SUMO |
| Machine learning | scikit-learn, Random Forest |
| Reinforcement learning | Proximal Policy Optimization (PPO) |
| Environmental data | OpenAQ, Open-Meteo |
| Frontend | React, Vite |
| Visualization | Leaflet, Recharts |
| Model/data artifacts | Joblib, CSV, JSON |

## Repository structure

```text
Greater-Noida-Urban-Digital-Twin/
├── backend/
│   ├── acquisition/
│   ├── evaluation/
│   ├── models/
│   ├── prediction/
│   ├── preprocessing/
│   ├── simulation/
│   ├── utils/
│   └── main.py
├── dashboard/
│   ├── src/
│   ├── package.json
│   └── package-lock.json
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

Large datasets, raw simulation outputs, local virtual environments, and secrets are intentionally excluded from normal Git tracking. Model artifacts that need version control should be managed with Git LFS.

## Prerequisites

- Python 3.10 or a compatible version supported by `requirements.txt`
- Node.js and npm
- Git
- SUMO, including its command-line tools and TraCI support, for simulation workflows

SUMO is required for running simulation workflows, but not necessarily for opening the dashboard against already available backend data.

## Setup and run

### 1. Clone the repository

```powershell
git clone https://github.com/Mayank223-rg/Greater-Noida-Urban-Digital-Twin.git
cd Greater-Noida-Urban-Digital-Twin
```

### 2. Set up the backend

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a local `.env` file from the example and fill in any required values:

```powershell
Copy-Item .env.example .env
```

Do not commit `.env` or place API keys, passwords, or credentials in source files.

Start FastAPI:

```powershell
uvicorn backend.main:app --reload
```

- Backend API: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs

### 3. Set up the dashboard

Open a second terminal:

```powershell
cd dashboard
npm install
npm run dev
```

Open the local URL printed by Vite, typically http://localhost:5173/.

Ensure the dashboard's API base URL points to the running backend. If the frontend uses a Vite environment variable for the API URL, configure it in a local `dashboard/.env` file according to the frontend code. Do not commit secrets.

## Selected API endpoints

| Endpoint | Purpose |
|---|---|
| `/api/pollution/metrics` | Pollution model metrics |
| `/api/pollution/predictions` | Stored pollution predictions |
| `/api/pollution/observations` | Pollution observations |
| `/api/pollution/stations` | Monitoring-station information |
| `/api/pollution/forecast` | Multi-horizon pollution forecasts |

For the complete current API schema, run the backend and open `/docs`.

## Current experimental results

The following are results recorded during project development. They should be interpreted within their experimental scope, not as guarantees of real-world performance.

### Traffic

- Processed traffic dataset: 96,576 hourly records.
- Unique road-segment identifiers: 4,024.
- Random Forest traffic-speed prediction: reported MAE of **8.49 km/h**.
- PPO evaluation: reported mean queue reduction of **61.29%** in a paired multi-seed simulation evaluation.

The PPO result is a simulation result, not a measured reduction in live Greater Noida traffic. A final research report should document the baselines, seeds, demand scenarios, and evaluation procedure.

### Air quality

The pollution dataset covers 29 days (11 October 2026 to 8 November 2026) and two selected monitoring stations.

| Pollutant | Model | MAE | RMSE | R² |
|---|---|---:|---:|---:|
| PM2.5 | Random Forest | 24.5246 | 44.9018 | 0.7629 |
| PM2.5 | Persistence baseline | 20.3732 | 37.7552 | 0.8324 |
| PM10 | Random Forest | 36.1250 | 61.0978 | 0.7235 |
| PM10 | Persistence baseline | 33.7615 | 53.7774 | 0.7858 |

The persistence baseline currently outperforms Random Forest for both pollutants. This is reported transparently and is an important direction for further model evaluation.

The 1-, 6-, 12-, and 24-hour forecasts are generated recursively from one-hour model predictions. Prediction errors may accumulate at longer horizons; these outputs are experimental estimates, not official air-quality or AQI forecasts.

## Data and model artifact policy

This Git repository is intended to hold source code, documentation, configuration templates, and selected versioned artifacts—not multi-gigabyte raw datasets or simulation dumps.

- Keep local datasets under project data directories, which are excluded by `.gitignore`.
- Do not commit `.env`, credentials, or private tokens.
- Use Git LFS for model binaries that must be versioned.
- For large datasets, use an appropriate dataset repository or external object storage and document retrieval steps.
- Check data-provider terms and attribution requirements before redistribution.

## Reproducibility notes and limitations

- Traffic data is generated using SUMO and synthetic traffic demand; it is not equivalent to continuously observed real-world traffic.
- Pollution data covers only two selected stations and 29 days.
- Pollution coverage is not established for all four study areas.
- Recursive multi-horizon forecasting can accumulate error.
- PPO control has been evaluated in simulation, not deployed to live traffic signals.
- Reproduction requires relevant datasets, SUMO network files, compatible software versions, and model artifacts. These large inputs are not all stored in this Git repository.

## Future work

- Expand and validate pollution-monitoring coverage.
- Evaluate pollution forecasts across multiple chronological splits and horizons.
- Compare additional forecasting methods against persistence.
- Report complete PPO baselines, reward/state/action definitions, and seed-wise results.
- Evaluate simulated emissions alongside queue and delay metrics.
- Validate the digital twin with real-world traffic observations.
- Improve reproducibility with documented data acquisition and experiment configuration.

## Citation

If you use this project in academic work, please cite the repository and associated research paper once its publication details are finalized.

**Authors:** [Add author names]  
**Affiliation:** [Add institution and department]  
**Research paper:** [Add title, venue, DOI, or URL when available]

## License

No license has been added yet. Until a license is selected, reuse and redistribution permissions are not explicitly granted. Add an appropriate license file before inviting external reuse.
