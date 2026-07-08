from fastapi.testclient import TestClient

from app.main import app


def test_health_route_reports_service_and_database_status():
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "RageReceipt API",
        "database": "ok",
        "api_prefix": "/api",
    }
