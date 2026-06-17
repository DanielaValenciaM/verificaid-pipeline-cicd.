import pytest
from fastapi.testclient import TestClient
from app.main import app, verifications


@pytest.fixture(autouse=True)
def clear_store():
    verifications.clear()
    yield
    verifications.clear()


client = TestClient(app)


class TestHealthCheck:
    def test_health_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_service_name(self):
        data = client.get("/health").json()
        assert data["service"] == "verificaid-api"
        assert data["status"] == "healthy"

    def test_health_includes_version(self):
        data = client.get("/health").json()
        assert data["version"] == "2.0.0"


class TestMetrics:
    def test_metrics_endpoint_returns_200(self):
        response = client.get("/metrics")
        assert response.status_code == 200

    def test_metrics_contains_prometheus_format(self):
        response = client.get("/metrics")
        assert "verificaid_requests_total" in response.text


class TestCreateVerification:
    def test_create_returns_201(self):
        payload = {"document_type": "national_id", "country_code": "CO", "client_id": "client-001"}
        response = client.post("/api/v1/verifications", json=payload)
        assert response.status_code == 201

    def test_create_returns_pending_status(self):
        payload = {"document_type": "passport", "country_code": "MX", "client_id": "client-002"}
        data = client.post("/api/v1/verifications", json=payload).json()
        assert data["status"] == "pending"
        assert data["document_type"] == "passport"

    def test_create_generates_unique_id(self):
        payload = {"document_type": "national_id", "country_code": "CO", "client_id": "client-001"}
        r1 = client.post("/api/v1/verifications", json=payload)
        r2 = client.post("/api/v1/verifications", json=payload)
        assert r1.json()["verification_id"] != r2.json()["verification_id"]


class TestGetVerification:
    def test_get_existing(self):
        payload = {"document_type": "driver_license", "country_code": "BR", "client_id": "client-003"}
        vid = client.post("/api/v1/verifications", json=payload).json()["verification_id"]
        response = client.get(f"/api/v1/verifications/{vid}")
        assert response.status_code == 200

    def test_get_nonexistent_returns_404(self):
        assert client.get("/api/v1/verifications/fake-id").status_code == 404


class TestListVerifications:
    def test_list_empty(self):
        data = client.get("/api/v1/verifications").json()
        assert data["total"] == 0

    def test_list_filters_by_client_id(self):
        for i in range(3):
            client.post("/api/v1/verifications", json={
                "document_type": "national_id", "country_code": "CO", "client_id": f"client-{i}",
            })
        data = client.get("/api/v1/verifications?client_id=client-1").json()
        assert data["total"] == 1
