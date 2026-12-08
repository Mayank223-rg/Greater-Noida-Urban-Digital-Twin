# Greater Noida Urban Digital Twin — React Overview Dashboard

A dark, responsive React/Vite overview dashboard for the Greater Noida urban traffic and pollution research project.

## Run locally

Requires Node.js 18+.

```bash
npm install
npm run dev
```

Open the local URL printed by Vite (normally http://localhost:5173).

To create a production build:

```bash
npm run build
npm run preview
```

## Data integrity notes

This dashboard is a **snapshot/prototype**, not a live city operations system. It intentionally labels synthetic, historical, satellite, community-sensor, and model-evaluation data separately.

- Traffic ML dataset: 96,576 hourly rows; 4,024 road segments; 24 simulated hours; SUMO synthetic traffic.
- Road segments by study area: Knowledge Park III 955; Knowledge Park V 451; Pari Chowk 1,484; Surajpur 1,134.
- Synthetic traffic activity percentages: 2.93%, 5.10%, 2.34%, 3.29%, respectively.
- Weather: Open-Meteo historical data for 2022-10-04; 96 area-hour records.
- Pollution master: 43,065 records across CPCB/XKDR, CREA satellite, OpenAQ and Anahad community sensor sources. Source dates, spatial coverage and temporal resolutions differ.
- Traffic speed model: chronological split MAE 8.4947 km/h, RMSE 11.809 km/h, R² 0.6796. This was better than the persistence baseline on that split.
- PM2.5 forecasting: tested RF and HistGradientBoosting experiments did not beat persistence. Best lag experiment persistence baseline MAE 19.5234 µg/m³, RMSE 34.3605, R² 0.7942.
- PPO traffic signal control: not yet trained/deployed. Junction-ranking experiment is in progress; no live adaptive control is represented.

The traffic activity chart uses actual area-wise synthetic SUMO activity percentages, not invented hourly values. No live metrics are invented or simulated in the UI.

## FastAPI integration

Start the backend from the project root:

```powershell
uvicorn backend.main:app --reload
```

Start this frontend in a separate terminal:

```bash
npm install
npm run dev
```

By default, the frontend calls `http://127.0.0.1:8000`. Override with `VITE_API_BASE_URL` in a `.env` file if needed.

Connected endpoints:
- `/api/dashboard/summary`
- `/api/rl/status`
- `/api/rl/evaluation`

The dashboard refreshes these responses every 30 seconds. Existing non-PPO snapshot cards and the source registry remain labelled as saved project data.
