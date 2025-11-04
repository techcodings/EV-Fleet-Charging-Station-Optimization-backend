import math, statistics
from typing import List, Tuple, Dict
from .models import *
from . import datasources as ds

def wh_km_with_weather(base_wh_km: float, temp_c: float) -> float:
    # very rough temp effect: colder => higher consumption
    delta = 0.7 if temp_c < 0 else 0.0
    penalty = max(0.0, (20.0 - temp_c) * 0.01)  # +1% per °C below 20
    return base_wh_km * (1.0 + penalty + delta)

async def naive_plan(req: FleetRequest) -> PlanResponse:
    # 1) route
    dist_km, dur_min, geom = await ds.osrm_route((req.origin.lat, req.origin.lon),
                                                 (req.destination.lat, req.destination.lon))
    # 2) weather near origin
    temp_c = await ds.open_meteo_temp(req.origin.lat, req.origin.lon)
    eff_wh_km = wh_km_with_weather(req.vehicle.consumption_wh_km, temp_c)

    energy_needed_kwh = (dist_km * eff_wh_km) / 1000.0
    avail_kwh_start = req.vehicle.battery_kwh * req.vehicle.soc_start
    usable_kwh = req.vehicle.battery_kwh * (1.0 - req.vehicle.soc_min)

    debug = {"temp_c": temp_c, "eff_wh_km": eff_wh_km}

    stops: List[ChargeStop] = []
    total_cost = 0.0
    soc = req.vehicle.soc_start
    remaining_km = dist_km
    position = req.origin

    # If trip fits in single charge:
    possible_km = (req.vehicle.battery_kwh * soc - req.vehicle.battery_kwh * req.vehicle.soc_min) * 1000.0 / eff_wh_km
    if possible_km >= dist_km:
        final_soc = soc - (energy_needed_kwh / req.vehicle.battery_kwh)
        return PlanResponse(
            route=RouteLeg(distance_km=dist_km, duration_min=dur_min,
                           geometry=[Waypoint(lat=p[0], lon=p[1]) for p in geom]),
            stops=[], final_soc=max(final_soc, req.vehicle.soc_min),
            total_energy_kwh=energy_needed_kwh,
            total_cost_usd=energy_needed_kwh * req.price_per_kwh,
            alerts=[],
            debug=debug
        )

    # else, greedily hop via the nearest charger every time we're close to reserve
    # choose the midpoint of the remaining route segment to search for chargers
    # (simple but works fine for demos)
    idx_mid = len(geom)//2
    mid_lat, mid_lon = geom[idx_mid][0], geom[idx_mid][1]

    # search chargers near the midpoint and near destination, merge
    chargers_mid = await ds.open_charge_map_along(mid_lat, mid_lon, dist_km=10, maxresults=20)
    chargers_dest = await ds.open_charge_map_along(req.destination.lat, req.destination.lon, dist_km=10, maxresults=20)
    chargers = chargers_mid + chargers_dest

    # Pick top 2 chargers by power (if power info exists) or just the first two
    def charger_info(poi):
        addr = poi.get("AddressInfo", {})
        title = addr.get("Title", "Charger")
        lat = addr.get("Latitude"); lon = addr.get("Longitude")
        power = 50.0
        conns = poi.get("Connections", [])
        if conns:
            kw = conns[0].get("PowerKW") or conns[0].get("Amps")
            if kw: power = float(kw)
        network = poi.get("OperatorInfo", {}).get("Title")
        return title, lat, lon, power, network

    picks = [charger_info(c) for c in chargers][:2]

    energy_to_arrive_reserve_kwh = ( (dist_km * eff_wh_km)/1000.0 ) - (avail_kwh_start - req.vehicle.battery_kwh*req.vehicle.soc_min)
    top_up_kwh = max(10.0, energy_to_arrive_reserve_kwh)  # ensure useful stop in demo
    per_stop = top_up_kwh / (len(picks) or 1)

    for (title, lat, lon, power, network) in picks:
        # arrive at charger with reserve
        arrive_soc = max(req.vehicle.soc_min, soc - 0.5*(soc-req.vehicle.soc_min))
        # charge amount bounded by vehicle and station
        added_kwh = min(per_stop, req.vehicle.battery_kwh*(1.0- arrive_soc) - 0.5)
        minutes = (added_kwh / min(power, req.vehicle.max_charge_kw)) * 60.0
        cost = added_kwh * req.price_per_kwh
        total_cost += cost
        soc = arrive_soc + added_kwh/req.vehicle.battery_kwh

        stops.append(ChargeStop(name=title, lat=lat, lon=lon, network=network,
                                power_kw=power, arrive_soc=round(arrive_soc,3),
                                charge_minutes=round(minutes,1),
                                energy_added_kwh=round(added_kwh,2),
                                cost_usd=round(cost,2)))

    final_soc = max(req.vehicle.soc_min, soc - 0.1)  # consume last leg roughly
    total_energy = energy_needed_kwh
    alerts = []
    if any(s.charge_minutes > 45 for s in stops):
        alerts.append("Long charging session detected (>45 min). Consider different station.")
    if temp_c < 5:
        alerts.append("Cold weather increases consumption; watch battery pre‑conditioning.")

    return PlanResponse(
        route=RouteLeg(distance_km=dist_km, duration_min=dur_min,
                       geometry=[Waypoint(lat=p[0], lon=p[1]) for p in geom]),
        stops=stops, final_soc=final_soc,
        total_energy_kwh=round(total_energy,2),
        total_cost_usd=round(total_cost,2),
        alerts=alerts,
        debug=debug
    )
