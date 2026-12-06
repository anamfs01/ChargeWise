import os
import sqlite3
from contextlib import closing, asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field
from app.scoring import evaluate

class Location(BaseModel):
    city: str = Field(min_length=1, max_length=100)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    traffic_density: float = Field(ge=0, le=100)
    population_density: float = Field(ge=0, le=100)
    charging_demand: float = Field(ge=0, le=100)
    competition: float = Field(ge=0, le=100)

class Result(Location):
    suitability_score: float
    recommendation: str

class Stored(Result):
    id: int


def connect():
    path = Path(os.getenv('DATABASE_PATH', 'data/chargewise.db'))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db

@asynccontextmanager
async def lifespan(app):
    with closing(connect()) as db, db:
        db.execute('''CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY, city TEXT NOT NULL, latitude REAL NOT NULL,
            longitude REAL NOT NULL, traffic_density REAL NOT NULL,
            population_density REAL NOT NULL, charging_demand REAL NOT NULL,
            competition REAL NOT NULL, suitability_score REAL NOT NULL,
            recommendation TEXT NOT NULL)''')
    yield

app = FastAPI(title='ChargeWise', description='Illustrative EV charging location scoring API', version='1.0.0', lifespan=lifespan)

@app.get('/')
def root():
    return {'service': 'ChargeWise', 'docs': '/docs'}

@app.get('/health')
def health():
    return {'status': 'healthy'}

@app.get('/ready')
def ready():
    try:
        with closing(connect()) as db:
            db.execute('SELECT id FROM locations LIMIT 1').fetchone()
    except sqlite3.Error:
        raise HTTPException(503, 'Database unavailable')
    return {'status': 'ready'}

@app.post('/locations/evaluate', response_model=Result)
def score(location: Location):
    value, label = evaluate(location.traffic_density, location.population_density, location.charging_demand, location.competition)
    return Result(**location.model_dump(), suitability_score=value, recommendation=label)

@app.post('/locations', response_model=Stored, status_code=201)
def create(location: Location):
    result = score(location).model_dump()
    with closing(connect()) as db, db:
        cursor = db.execute('INSERT INTO locations (city, latitude, longitude, traffic_density, population_density, charging_demand, competition, suitability_score, recommendation) VALUES (:city, :latitude, :longitude, :traffic_density, :population_density, :charging_demand, :competition, :suitability_score, :recommendation)', result)
        return {'id': cursor.lastrowid, **result}

@app.get('/locations', response_model=list[Stored])
def locations():
    with closing(connect()) as db:
        return [dict(row) for row in db.execute('SELECT * FROM locations ORDER BY id')]

@app.get('/recommendations', response_model=list[Stored])
def recommendations(limit: int = 10):
    if not 1 <= limit <= 100:
        raise HTTPException(422, 'Limit must be between 1 and 100')
    with closing(connect()) as db:
        return [dict(row) for row in db.execute('SELECT * FROM locations ORDER BY suitability_score DESC, id LIMIT ?', (limit,))]

@app.get('/locations/{location_id}', response_model=Stored)
def retrieve(location_id: int):
    with closing(connect()) as db:
        row = db.execute('SELECT * FROM locations WHERE id = ?', (location_id,)).fetchone()
        if row is None:
            raise HTTPException(404, 'Location not found')
        return dict(row)

@app.delete('/locations/{location_id}', status_code=204)
def delete(location_id: int):
    with closing(connect()) as db, db:
        if not db.execute('DELETE FROM locations WHERE id = ?', (location_id,)).rowcount:
            raise HTTPException(404, 'Location not found')
    return Response(status_code=204)
