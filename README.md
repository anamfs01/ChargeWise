# ChargeWise
![CI](https://github.com/anamfs01/ChargeWise/actions/workflows/ci.yml/badge.svg)
A portfolio proof of concept for EV charging location evaluation, focused on backend engineering and DevOps. Scores use hypothetical normalized inputs, not measured geographic data or a trained AI model.

## Architecture

```mermaid
flowchart LR
    Client[Swagger / HTTP client] --> API[FastAPI + Pydantic]
    API --> Score[Scoring service]
    API --> DB[(SQLite)]
    Git[Git push] --> Tests[Pytest] --> Build[Docker build] --> Smoke[Readiness smoke test]
```

## Local setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Try POST /locations with:

```json
{"city":"Paderborn","latitude":51.7189,"longitude":8.7575,"traffic_density":85,"population_density":75,"charging_demand":90,"competition":25}
```

Expected score: 83.25, High potential. GET /recommendations ranks saved locations. POST /locations/evaluate scores without saving. GET /locations and GET /locations/{location_id} retrieve saved records; DELETE removes one. /health checks liveness; /ready checks database access.

## Docker

With Docker Desktop running, stop the local server first, then run `docker compose up --build -d`. Open the same Swagger URL. `docker compose logs` shows server logs; `docker compose down` stops the service. A named volume preserves database data.

## CI

GitHub Actions runs tests, builds the image and checks container readiness on pushes and pull requests. This is continuous integration, not automated cloud deployment.

## Design decisions and limitations

- Weighted score = 0.30 traffic + 0.20 population + 0.35 demand + 0.15 (100 - competition). Scores >=75 are high, >=50 moderate, otherwise low. Weights and thresholds are illustrative and unvalidated.
- Coordinates are validated and stored but do not drive the score. No external geographic data is fetched.
- SQLite minimizes setup; parameterized SQL prevents SQL injection in queries. PostgreSQL/PostGIS would be appropriate to evaluate for larger workloads and spatial queries.
- The scoring module is independent of HTTP and storage, enabling isolated tests and future model replacement.
- This local prototype has no authentication, production deployment, update endpoint, or production monitoring. Do not expose it publicly without additional security and operational work.
- Starter implementation generated with AI assistance; review, run and understand it before presenting it as portfolio work.
