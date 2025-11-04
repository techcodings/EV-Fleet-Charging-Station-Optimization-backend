# EV Fleet & Charging Optimization — Starter

This is a working starter that calls **real public data sources** at runtime:

- **Routing**: OSRM public API (no key) — fastest driving route and ETA.
- **Charging data**: Open Charge Map (no key for small usage).
- **Weather**: Open‑Meteo (no key).

> You can replace heuristics with your RL/Temporal‑GNN later. The interfaces are already separated in `optimizer.py`.

## Quick start (backend)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
uvicorn app.main:api --reload --port 8000
```

The interactive docs will be at: `http://localhost:8000/docs`

## Quick start (frontend)

```bash
cd frontend
npm i
npm run dev
```

Then open the printed localhost URL. Fill the form and hit **Plan** — you’ll see the route on the map, charge stops, a schedule table, cost/energy charts and alert banners.

## Environment variables (optional)

- `OPENCHARGEMAP_API_KEY` — not required for light usage but supported.
- `OSRM_BASE_URL` — defaults to `https://router.project-osrm.org`. If you run your own OSRM, change it here.
