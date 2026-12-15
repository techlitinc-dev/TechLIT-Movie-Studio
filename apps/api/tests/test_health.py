def test_health_live(client):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "techlit-api"}


def test_version(client):
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json()["service"] == "techlit-api"
