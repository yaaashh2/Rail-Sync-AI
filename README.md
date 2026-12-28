# Rail-Sync AI

A railway maintenance planning and automated block-scheduling system combining a Python **FastAPI** prioritization engine with a **React + Vite + Leaflet** interactive dashboard.

## Screenshots

### Live War Room Dashboard
![Rail-Sync AI Live War Room](docs/war-room.png)

### GIS Map View
![Rail-Sync AI GIS Map View](docs/gis-map.png)

## Architecture & Project Structure

- **`api.py`:** Root FastAPI service exposing endpoints for prioritized defects (`/api/defects`, `/api/defects/summary`), optimized weekly block plans (`/api/schedule/weekly`), and train timetable occupancy (`/api/trains`, `/api/trains/occupancy`).
- **`prioritization_engine.py`:** 100-point rule-based criticality scoring model (severity, overdue duration, safety impact, system criticality) with an optional Random Forest cross-validation layer.
- **`block_scheduler.py`:** Priority-first greedy maintenance block scheduler that identifies free track occupancy gaps across `COA` timetables and groups section tasks.
- **`generate_mock_data.py` & `mock_data/`:** Synthetic railway maintenance datasets (`TMS`, `SMMS`, `TDMS`, and `COA` timetables).
- **`railway-dashboard/`:** Standalone React + Vite + Tailwind + Leaflet frontend paired with `railway-dashboard/main.py` for interactive visualization.

## Running Locally

### 1. Root Prioritization & Scheduling API

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python generate_mock_data.py   # optional: regenerate mock datasets
uvicorn api:app --reload --port 8000
```

### 2. Interactive Dashboard (`railway-dashboard/`)

Backend:

```bash
cd railway-dashboard
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Frontend (in a second terminal):

```bash
cd railway-dashboard
npm install
npm run dev
```
