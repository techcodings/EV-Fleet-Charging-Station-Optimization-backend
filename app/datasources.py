import os, math, httpx
from typing import List, Tuple

OSRM_BASE = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")

async def osrm_route(origin: Tuple[float,float], dest: Tuple[float,float]):
    # coords are (lat, lon)
    coords = f"{origin[1]},{origin[0]};{dest[1]},{dest[0]}"
    url = f"{OSRM_BASE}/route/v1/driving/{coords}?overview=full&geometries=geojson"
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    route = data["routes"][0]
    distance_km = route["distance"] / 1000.0
    duration_min = route["duration"] / 60.0
    geom = route["geometry"]["coordinates"]
    # return as (lat,lon)
    geometry = [(latlon[1], latlon[0]) for latlon in geom]
    return distance_km, duration_min, geometry

async def open_charge_map_along(lat: float, lon: float, dist_km=5.0, maxresults=20):
    api_key = os.getenv("OPENCHARGEMAP_API_KEY", None)
    params = {
        "output": "json",
        "latitude": lat, "longitude": lon,
        "distance": dist_km, "distanceunit": "KM",
        "maxresults": maxresults
    }
    headers = {"X-API-Key": api_key} if api_key else {}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get("https://api.openchargemap.io/v3/poi/", params=params, headers=headers)
        r.raise_for_status()
        return r.json()

async def open_meteo_temp(lat: float, lon: float):
    # temperature (°C) now
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url); r.raise_for_status()
    return r.json().get("current", {}).get("temperature_2m", 20.0)
