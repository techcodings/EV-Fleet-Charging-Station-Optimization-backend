from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class Waypoint(BaseModel):
    lat: float
    lon: float

class VehicleSpec(BaseModel):
    name: str = "van-40kwh"
    battery_kwh: float = 40.0
    soc_start: float = 0.8   # 80%
    soc_min: float = 0.1     # 10% reserve
    consumption_wh_km: float = 180.0  # base Wh/km
    max_charge_kw: float = 50.0       # on DC fast charger

class FleetRequest(BaseModel):
    origin: Waypoint
    destination: Waypoint
    vehicle: VehicleSpec = VehicleSpec()
    depart_unix: Optional[int] = None
    price_per_kwh: float = 0.16

class RouteLeg(BaseModel):
    distance_km: float
    duration_min: float
    geometry: List[Waypoint]

class ChargeStop(BaseModel):
    name: str
    lat: float
    lon: float
    network: Optional[str] = None
    power_kw: float = 50.0
    arrive_soc: float
    charge_minutes: float
    energy_added_kwh: float
    cost_usd: float

class PlanResponse(BaseModel):
    route: RouteLeg
    stops: List[ChargeStop] = []
    final_soc: float
    total_energy_kwh: float
    total_cost_usd: float
    alerts: List[str] = []
    debug: Dict = {}
