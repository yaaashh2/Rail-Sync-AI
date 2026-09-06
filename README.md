# Rail-Sync AI

Rail-Sync AI is a railway maintenance planning dashboard that prioritizes work orders and generates weekly maintenance block schedules from railway asset and backlog data.

## Project Structure

- `api.py`, `prioritization_engine.py`, and `block_scheduler.py`: scheduling and prioritization logic
- `mock_data/`: sample railway asset, backlog, and schedule data
- `railway-dashboard/`: React and Vite dashboard with the FastAPI integration

## Run the Dashboard

Start the API from the dashboard directory:

```bash
cd railway-dashboard
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal, start the frontend:

```bash
cd railway-dashboard
npm install
npm run dev
```

Open the local URL printed by Vite in your browser.

## Generate Mock Data

```bash
python generate_mock_data.py
```