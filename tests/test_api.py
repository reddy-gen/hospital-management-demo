from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_patients():
    response = client.get("/api/patients")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_create_patient():
    response = client.post(
        "/api/patients",
        json={
            "full_name": "Test Synthetic Patient",
            "age": 27,
            "gender": "Other",
            "phone": "9000000100",
        },
    )
    assert response.status_code == 201
    assert response.json()["full_name"] == "Test Synthetic Patient"
