from fastapi import status


def test_health_check_endpoint(client):
    """Test 1: GET /health returns 200 OK and healthy service response."""
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert "REVIVE" in data["service"]
