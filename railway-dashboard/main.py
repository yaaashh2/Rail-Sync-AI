from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import random

app = FastAPI()

# This allows your React frontend to talk to this Python backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/stats")
def get_stats():
    # In a real app, this calculates from a database. We simulate the AI logic here.
    return {
        "downtimeSaved": f"{random.randint(350, 500)} Hours",
        "moneySaved": f"₹ {round(random.uniform(7.0, 9.9), 1)} Cr",
        "activeBlocks": random.randint(10, 15),
        "criticalAlerts": random.randint(1, 4)
    }

@app.get("/api/schedule")
def get_schedule():
    # This simulates our optimization algorithm grouping tasks together
    return [
        { "id": 1, "type": "TMS (Track)", "location": "Sector 4 - Alpha", "time": "02:00 - 05:00", "priority": "High", "status": "Scheduled" },
        { "id": 2, "type": "SMMS (Signal)", "location": "Sector 4 - Alpha", "time": "02:00 - 05:00", "priority": "Medium", "status": "Piggybacked" },
        { "id": 3, "type": "TDMS (OHE Wire)", "location": "Sector 9 - Beta", "time": "09:00 - 11:30", "priority": "Critical", "status": "Pending Approval" },
        { "id": 4, "type": "TMS (Track)", "location": "Sector 12 - Delta", "time": "14:00 - 16:00", "priority": "Low", "status": "Scheduled" },
        { "id": 5, "type": "TDMS (Electrical)", "location": "Sector 12 - Delta", "time": "14:00 - 16:00", "priority": "Low", "status": "Piggybacked" }
    ]