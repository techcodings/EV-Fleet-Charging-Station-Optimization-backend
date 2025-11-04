from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .models import *
from .optimizer import naive_plan

api = FastAPI(title="EV Fleet & Charging Optimization API", version="0.1.0")
api.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

@api.get("/health")
def health():
    return {"ok": True}

@api.post("/plan", response_model=PlanResponse)
async def plan(req: FleetRequest):
    return await naive_plan(req)

@api.post("/utilization")
async def utilization(dummy: dict):
    # placeholder heatmap points (replace with your telemetry)
    points = [
        {"lat": 37.7749, "lon": -122.4194, "value": 0.8},
        {"lat": 37.7849, "lon": -122.4294, "value": 0.6},
        {"lat": 37.7649, "lon": -122.4094, "value": 0.3},
    ]
    return {"points": points}

@api.post("/simulate")
async def simulate(req: FleetRequest):
    # example: compare base vs. +20% traffic time
    base = await naive_plan(req)
    slower = base.model_copy(deep=True)
    slower.route.duration_min *= 1.2
    slower.total_cost_usd *= 1.0  # cost same
    return {"baseline": base, "heavyTraffic": slower}

@api.post("/alerts")
async def alerts(req: FleetRequest):
    plan = await naive_plan(req)
    out = [{"type": "battery", "message": "Low buffer (<15%) near destination."}] if plan.final_soc < 0.15 else []
    for a in plan.alerts:
        out.append({"type": "info", "message": a})
    return {"alerts": out}
