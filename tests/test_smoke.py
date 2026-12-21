from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_eval_token():
    response = client.post("/api/eval/token", json={
        "diet": "veg", "allergens": ["peanut"], "city": "Kanpur", "budget": 500
    })
    assert response.status_code == 200
    assert isinstance(response.json().get("token"), str)
