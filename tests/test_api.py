import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.scoring import evaluate

SAMPLE = dict(city='Paderborn', latitude=51.7189, longitude=8.7575, traffic_density=85, population_density=75, charging_demand=90, competition=25)

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_PATH', str(tmp_path / 'test.db'))
    with TestClient(app) as c:
        yield c

@pytest.mark.parametrize('inputs,expected', [((85,75,90,25),(83.25,'High potential')), ((0,0,0,100),(0,'Low potential')), ((100,100,100,0),(100,'High potential')), ((50,50,50,50),(50,'Moderate potential'))])
def test_score(inputs, expected):
    assert evaluate(*inputs) == expected

def test_health(client):
    assert client.get('/health').status_code == 200
    assert client.get('/ready').status_code == 200

def test_evaluate(client):
    assert client.post('/locations/evaluate', json=SAMPLE).json()['suitability_score'] == 83.25
    assert client.get('/locations').json() == []

def test_validation(client):
    assert client.post('/locations', json={**SAMPLE, 'traffic_density': 150}).status_code == 422

def test_persistence_and_ranking(client):
    a = client.post('/locations', json=SAMPLE)
    assert a.status_code == 201
    b = client.post('/locations', json={**SAMPLE, 'traffic_density': 0})
    i = a.json()['id']
    assert client.get(f'/locations/{i}').json() == a.json()
    assert len(client.get('/locations').json()) == 2
    assert client.get('/recommendations?limit=1').json() == [a.json()]
    assert client.delete(f'/locations/{i}').status_code == 204
    assert client.get(f'/locations/{i}').status_code == 404
    assert client.delete(f'/locations/{i}').status_code == 404
    assert client.get('/locations').json() == [b.json()]
