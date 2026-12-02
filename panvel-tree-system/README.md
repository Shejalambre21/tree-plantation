# Panvel Tree Plantation System (backend prototype)

FastAPI + PostgreSQL/PostGIS. Frontend (React + Vite + Leaflet) goes in `frontend/`.

## Run
```bash
docker compose up -d                       # PostGIS on :5432
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env     # fill in keys
python -m scripts.import_data --species ../data/Tree_Suggestion_Sheet_Enriched.csv \
       --wards ../data/Ward_Master.xlsx --kml-dir ../data/kml
python -m scripts.create_officer officer@nmmc.in "Officer" 9876543210 'Passw0rd123'
uvicorn app.main:app --reload --port 8000  # docs at http://localhost:8000/docs
python tests/test_core.py                  # parsing / matching / EXIF / canopy tests (no DB needed)
```
If the ward KML server (103.14.97.236) is unreachable from your machine, download each KML in a browser
and save as `data/kml/ward_<no>.kml`; the importer reads that folder first.

## Species matching rules (rule-based, no AI) - `app/services/matching.py`
Site values come from the allotted location (soil pH, soil type, sunlight, optional rainfall) plus Panvel
climate defaults in `.env` (rainfall, temperature). Max 100 points:

| Criterion   | Pts | Full points                         | Half points                    | Zero          |
|-------------|-----|-------------------------------------|--------------------------------|---------------|
| Soil type   | 25  | any shared token (sandy/loamy/clayey/silty/laterite/black...) | -               | no overlap    |
| Soil pH     | 25  | inside species range                | within 0.5 of range            | further       |
| Rainfall    | 20  | inside species range                | within 300 mm                  | further       |
| Sunlight    | 15  | same, or species is "partial to full" | -                            | 0.4 if one step off |
| Temperature | 15  | inside species range                | within 3 C                     | further       |

`score = earned / available * 100`. A criterion with missing data is listed as "not scored" and excluded
from `available` (never silently counted). Results below `min_score` (default 40) are hidden; ties break on
number of matched criteria. Every result carries a plain-text `reason`.

## Health classification rules - `app/services/health.py::classify` (thresholds in `.env`/config)
1. green fraction < 0.05 -> DEAD
2. Pl@ntNet disease score >= 0.50 -> DISEASED
3. yellow/brown fraction >= 0.25 -> DISEASED
4. else ALIVE_HEALTHY

## Frontend (React + Vite) - `frontend/`
```bash
cd frontend
npm install
npm run dev            # http://localhost:5173
```
`.env` controls the mode:
- `VITE_USE_MOCK=true`  - sample data, **no backend needed**. Log in as `citizen@demo.in` or `officer@demo.in`, password `Demo1234`.
- `VITE_USE_MOCK=false` - talks to the API at `VITE_API_URL` (default http://localhost:8000). Log in with real accounts.

Screens: login/signup (validated like the backend) -> citizens get *Choose trees* and *Plant and inspect*;
officers/admins get the *Officer dashboard*. Wrong-role URLs redirect to your home screen.
Real-mode CORS is already allowed for http://localhost:5173 in `backend/app/main.py`.
