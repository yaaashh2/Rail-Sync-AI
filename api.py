# -*- coding: utf-8 -*-
"""
Railway Automatic Block Planning System
=========================================
FastAPI Backend
-----------------------------------
Serves the prioritized maintenance backlog, weekly block schedule,
and train timetable as JSON REST endpoints.

Endpoints:
    GET  /                        Health check + API index
    GET  /api/defects             Prioritized maintenance backlog
    GET  /api/defects/summary     Aggregated stats for dashboard cards
    GET  /api/schedule/weekly     Optimized weekly block plan (runs scheduler)
    GET  /api/trains              Train timetable (COA)
    GET  /api/trains/occupancy    Per-track occupancy windows

Run:
    uvicorn api:app --reload --port 8000

Dependencies:
    pip install fastapi uvicorn pandas
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# ---------------------------------------------------------------------------
# Import project modules (add project root to sys.path)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from prioritization_engine import (
    build_master_backlog,
    compute_criticality_score,
    assign_priority_band,
    run_random_forest,
    SAFETY_WEIGHTS,
    SYSTEM_CRITICALITY,
)
from block_scheduler import (
    load_data as scheduler_load_data,
    build_occupancy_map,
    find_all_gaps,
    group_tasks_by_section,
    greedy_schedule,
    build_weekly_schedule,
    MIN_BLOCK_HOURS,
    MAX_BLOCK_HOURS,
    PLANNING_DAYS,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DATA_DIR = Path("mock_data")

# ---------------------------------------------------------------------------
# FastAPI Application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Railway Block Planning API",
    description=(
        "REST API for the Railway Automatic Block Planning System. "
        "Exposes prioritized maintenance defects, weekly block scheduling, "
        "and train timetable data."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow all origins for hackathon demo (tighten in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def df_to_records(df: pd.DataFrame) -> list[dict]:
    """Convert a DataFrame to a list of dicts, handling NaN -> None."""
    return json.loads(df.to_json(orient="records", date_format="iso"))


def load_backlog_from_disk() -> pd.DataFrame:
    """Load pre-computed backlog CSV if available, else recompute."""
    csv_path = DATA_DIR / "master_backlog.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    # Recompute on-the-fly
    master = build_master_backlog()
    master["Criticality_Score"] = master.apply(compute_criticality_score, axis=1)
    master["Priority_Band"] = master["Criticality_Score"].apply(assign_priority_band)
    master = master.sort_values("Criticality_Score", ascending=False).reset_index(drop=True)
    master.index += 1
    master.index.name = "Rank"
    return master


def load_coa_from_disk() -> pd.DataFrame:
    """Load COA timetable CSV."""
    csv_path = DATA_DIR / "COA.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="COA.csv not found. Run generate_mock_data.py first.")
    return pd.read_csv(csv_path)


# ---------------------------------------------------------------------------
# Startup event  -  warm the cache
# ---------------------------------------------------------------------------
_cache: dict = {}


@app.on_event("startup")
async def startup_load():
    """Pre-load data into memory on startup for fast responses."""
    print("[API] Loading data into cache ...")
    try:
        _cache["backlog"] = load_backlog_from_disk()
        _cache["coa"] = load_coa_from_disk()
        print(f"[API] Backlog : {len(_cache['backlog'])} tasks cached")
        print(f"[API] COA     : {len(_cache['coa'])} train schedules cached")
    except Exception as e:
        print(f"[API] Warning: Could not pre-load data: {e}")


# ---------------------------------------------------------------------------
# ENDPOINT : Health Check / Index
# ---------------------------------------------------------------------------
@app.get("/", tags=["System"])
async def root():
    """API health check and endpoint index."""
    return {
        "service": "Railway Block Planning API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "GET /api/defects":            "Prioritized maintenance backlog",
            "GET /api/defects/summary":    "Dashboard summary stats",
            "GET /api/schedule/weekly":    "Run scheduler and get weekly block plan",
            "GET /api/trains":             "Train timetable (COA)",
            "GET /api/trains/occupancy":   "Per-track occupancy windows",
            "GET /docs":                   "Interactive Swagger UI",
        },
    }


# ---------------------------------------------------------------------------
# ENDPOINT : GET /api/defects
# ---------------------------------------------------------------------------
@app.get("/api/defects", tags=["Defects"])
async def get_defects(
    system: Optional[str] = Query(None, description="Filter by system: TMS, SMMS, TDMS"),
    severity_min: Optional[int] = Query(None, ge=1, le=5, description="Minimum severity"),
    severity_max: Optional[int] = Query(None, ge=1, le=5, description="Maximum severity"),
    priority: Optional[str] = Query(None, description="Filter by priority band: P1, P2, P3, P4"),
    status: Optional[str] = Query(None, description="Filter by repair status"),
    limit: int = Query(300, ge=1, le=1000, description="Max results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
):
    """
    Returns the current prioritized backlog of maintenance tasks.

    The backlog merges TMS (Track), SMMS (Signal/Telecom), and TDMS
    (Traction/Electrical) defects, scored by the AI prioritization engine.
    Tasks are sorted by Criticality Score (highest first).
    """
    df = _cache.get("backlog")
    if df is None:
        df = load_backlog_from_disk()
        _cache["backlog"] = df

    # Apply filters
    if system:
        df = df[df["Source_System"].str.upper() == system.upper()]
    if severity_min is not None:
        df = df[df["Severity"] >= severity_min]
    if severity_max is not None:
        df = df[df["Severity"] <= severity_max]
    if priority:
        df = df[df["Priority_Band"].str.contains(priority.upper())]
    if status:
        df = df[df["Repair_Status"].str.lower() == status.lower()]

    total = len(df)
    df = df.iloc[offset : offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(df),
        "filters_applied": {
            k: v for k, v in {
                "system": system, "severity_min": severity_min,
                "severity_max": severity_max, "priority": priority,
                "status": status,
            }.items() if v is not None
        },
        "data": df_to_records(df),
    }


# ---------------------------------------------------------------------------
# ENDPOINT : GET /api/defects/summary
# ---------------------------------------------------------------------------
@app.get("/api/defects/summary", tags=["Defects"])
async def get_defects_summary():
    """
    Aggregated statistics for dashboard cards and charts.
    Returns counts by priority, system, severity, and status.
    """
    df = _cache.get("backlog")
    if df is None:
        df = load_backlog_from_disk()
        _cache["backlog"] = df

    summary = {
        "total_tasks": len(df),
        "timestamp": datetime.now().isoformat(),
        "by_priority": df["Priority_Band"].value_counts().sort_index().to_dict(),
        "by_system": {},
        "by_severity": df["Severity"].value_counts().sort_index().to_dict(),
        "by_status": df["Repair_Status"].value_counts().to_dict(),
        "score_stats": {
            "min": round(float(df["Criticality_Score"].min()), 2),
            "max": round(float(df["Criticality_Score"].max()), 2),
            "mean": round(float(df["Criticality_Score"].mean()), 2),
            "median": round(float(df["Criticality_Score"].median()), 2),
        },
    }

    # Per-system breakdown
    for system, grp in df.groupby("Source_System"):
        summary["by_system"][system] = {
            "count": len(grp),
            "avg_score": round(float(grp["Criticality_Score"].mean()), 2),
            "max_score": round(float(grp["Criticality_Score"].max()), 2),
            "p1_count": int((grp["Priority_Band"] == "P1 - CRITICAL").sum()),
        }

    return summary


# ---------------------------------------------------------------------------
# ENDPOINT : GET /api/schedule/weekly
# ---------------------------------------------------------------------------
@app.get("/api/schedule/weekly", tags=["Schedule"])
async def get_weekly_schedule(
    planning_days: int = Query(7, ge=1, le=14, description="Number of days to plan"),
    recompute: bool = Query(False, description="Force recompute instead of using cached data"),
):
    """
    Runs the block scheduling algorithm and returns the optimized weekly
    maintenance block plan.

    The scheduler:
    1. Finds gaps in the train timetable where no train is scheduled.
    2. Groups co-located tasks from different departments.
    3. Assigns highest-priority tasks first (greedy algorithm).

    Returns a grouped schedule: one entry per block window with all
    assigned tasks listed.
    """
    # Try cached/pre-computed schedule first
    cached_path = DATA_DIR / "weekly_block_schedule.json"
    if not recompute and cached_path.exists():
        with open(cached_path, "r") as f:
            schedule_data = json.load(f)

        # Also load the detail view
        detail_path = DATA_DIR / "schedule_detail.csv"
        detail_records = []
        if detail_path.exists():
            detail_df = pd.read_csv(detail_path)
            detail_records = df_to_records(detail_df)

        return {
            "status": "cached",
            "planning_days": planning_days,
            "timestamp": datetime.now().isoformat(),
            "total_blocks": len(schedule_data),
            "schedule": schedule_data,
            "detail": detail_records,
        }

    # Recompute from scratch
    print("[API] Recomputing weekly schedule ...")

    backlog = _cache.get("backlog")
    if backlog is None:
        backlog = load_backlog_from_disk()

    coa = _cache.get("coa")
    if coa is None:
        coa = load_coa_from_disk()

    coa = coa.copy()
    coa["Start_DT"] = pd.to_datetime(coa["Start_Time"])
    coa["End_DT"] = pd.to_datetime(coa["End_Time"])
    coa_active = coa[coa["Status"] != "Cancelled"].copy()

    # Build occupancy + find gaps
    occupancy_map = build_occupancy_map(coa_active)
    coa_dates = coa_active["Start_DT"].dt.date
    latest_date = coa_dates.max()
    base_date = latest_date - timedelta(days=planning_days - 1)
    planning_date_list = [base_date + timedelta(days=i) for i in range(planning_days)]

    all_gaps = find_all_gaps(occupancy_map, planning_date_list)

    if not all_gaps:
        raise HTTPException(
            status_code=500,
            detail="No usable gaps found in the timetable for the planning window.",
        )

    # Run greedy scheduler
    schedule_df, unscheduled_df, _ = greedy_schedule(backlog, all_gaps)
    weekly = build_weekly_schedule(schedule_df)

    # Build response
    schedule_records = df_to_records(weekly.reset_index()) if not weekly.empty else []
    detail_records = df_to_records(schedule_df) if not schedule_df.empty else []
    unscheduled_records = df_to_records(unscheduled_df) if not unscheduled_df.empty else []

    multi_dept = len(weekly[weekly["Multi_Dept_Block"] == "Yes"]) if not weekly.empty else 0

    return {
        "status": "recomputed",
        "planning_days": planning_days,
        "planning_window": {
            "start": str(base_date),
            "end": str(base_date + timedelta(days=planning_days - 1)),
        },
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_blocks": len(schedule_records),
            "total_task_assignments": len(detail_records),
            "unscheduled_tasks": len(unscheduled_records),
            "multi_department_blocks": multi_dept,
        },
        "schedule": schedule_records,
        "detail": detail_records,
        "unscheduled": unscheduled_records,
    }


# ---------------------------------------------------------------------------
# ENDPOINT : GET /api/trains
# ---------------------------------------------------------------------------
@app.get("/api/trains", tags=["Trains"])
async def get_trains(
    track_id: Optional[str] = Query(None, description="Filter by Track ID"),
    train_type: Optional[str] = Query(None, description="Filter by train type"),
    status: Optional[str] = Query(None, description="Filter by status: On Time, Delayed, Cancelled"),
    day: Optional[str] = Query(None, description="Filter by day of week: Monday, Tuesday, etc."),
    limit: int = Query(100, ge=1, le=500, description="Max results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
):
    """
    Returns the current train timetable (COA - Certificate of Attendance).

    Each record shows when a specific track is occupied by a train,
    including start/end times, duration, delays, and status.
    """
    df = _cache.get("coa")
    if df is None:
        df = load_coa_from_disk()
        _cache["coa"] = df

    # Apply filters
    if track_id:
        df = df[df["Track_ID"].str.upper() == track_id.upper()]
    if train_type:
        df = df[df["Train_Type"].str.lower() == train_type.lower()]
    if status:
        df = df[df["Status"].str.lower() == status.lower()]
    if day:
        df = df[df["Day_of_Week"].str.lower() == day.lower()]

    total = len(df)
    df = df.iloc[offset : offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(df),
        "data": df_to_records(df),
    }


# ---------------------------------------------------------------------------
# ENDPOINT : GET /api/trains/occupancy
# ---------------------------------------------------------------------------
@app.get("/api/trains/occupancy", tags=["Trains"])
async def get_track_occupancy():
    """
    Returns per-track occupancy summary: how many trains use each track,
    total occupied hours, and busiest time windows.

    Useful for visualizing track utilisation on the frontend.
    """
    df = _cache.get("coa")
    if df is None:
        df = load_coa_from_disk()
        _cache["coa"] = df

    active = df[df["Status"] != "Cancelled"].copy()

    occupancy = []
    for track_id, grp in active.groupby("Track_ID"):
        total_minutes = grp["Duration_Min"].sum()
        total_delay = grp["Delay_Min"].sum()
        occupancy.append({
            "track_id": track_id,
            "total_trains": len(grp),
            "total_occupied_hours": round(total_minutes / 60, 1),
            "total_delay_hours": round(total_delay / 60, 1),
            "avg_duration_min": round(grp["Duration_Min"].mean(), 1),
            "train_types": grp["Train_Type"].value_counts().to_dict(),
            "busiest_day": grp["Day_of_Week"].value_counts().idxmax() if len(grp) > 0 else None,
        })

    # Sort by busiest tracks first
    occupancy.sort(key=lambda x: -x["total_trains"])

    return {
        "total_tracks": len(occupancy),
        "total_active_trains": len(active),
        "data": occupancy,
    }


# ---------------------------------------------------------------------------
# Main  -  run with uvicorn
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("  RAILWAY BLOCK PLANNING API SERVER")
    print("=" * 60)
    print("  Endpoints:")
    print("    GET  /api/defects          Prioritized backlog")
    print("    GET  /api/defects/summary  Dashboard stats")
    print("    GET  /api/schedule/weekly  Weekly block plan")
    print("    GET  /api/trains           Train timetable")
    print("    GET  /api/trains/occupancy Track utilisation")
    print("    GET  /docs                 Swagger UI")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
