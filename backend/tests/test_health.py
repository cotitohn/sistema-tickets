def test_health_ok(client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_database_unavailable(client_db_down) -> None:
    response = client_db_down.get("/api/health")
    assert response.status_code == 503
    assert response.json() == {"detail": "Base de datos no disponible"}
    assert "db down" not in response.text


def test_docs_hidden_outside_development(client) -> None:
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
