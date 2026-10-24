from datetime import datetime, timezone


def test_valid_reading(client, device_headers, valid_reading_payload):
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 201
    body = response.json()
    assert body["duplicada"] is False
    assert body["estado_fisico"] == "ocupado"
    assert body["valor_distancia_cm"] == 20.5

    space = client.get("/api/espacios/1").json()
    assert space["estado_fisico"] == "ocupado"
    assert space["lectura_vigente"] is True


def test_distance_at_threshold_is_free(client, device_headers, valid_reading_payload):
    valid_reading_payload["valor_distancia_cm"] = 50.0
    valid_reading_payload["clave_idempotencia"] = "lectura-en-umbral-0001"
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 201
    assert response.json()["estado_fisico"] == "libre"


def test_distance_below_threshold_is_occupied(client, device_headers, valid_reading_payload):
    valid_reading_payload["valor_distancia_cm"] = 49.9
    valid_reading_payload["clave_idempotencia"] = "lectura-bajo-umbral-0001"
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 201
    assert response.json()["estado_fisico"] == "ocupado"


def test_reading_for_nonexistent_space(client, device_headers, valid_reading_payload):
    valid_reading_payload["id_espacio"] = 999
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "espacio_no_encontrado"


def test_invalid_distance(client, device_headers, valid_reading_payload):
    valid_reading_payload["valor_distancia_cm"] = -1
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "distancia_invalida"


def test_unauthorized_device(client, valid_reading_payload):
    response = client.post(
        "/api/lecturas",
        headers={"X-Device-ID": "desconocido", "X-Device-Key": "incorrecta"},
        json=valid_reading_payload,
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "dispositivo_no_autorizado"


def test_duplicate_reading_is_idempotent(client, device_headers, valid_reading_payload):
    first = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)
    second = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["duplicada"] is True
    assert second.json()["id"] == first.json()["id"]


def test_reading_without_valid_distance(client, device_headers):
    payload = {
        "id_espacio": 1,
        "valor_distancia_cm": None,
        "lectura_valida": False,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "clave_idempotencia": "lectura-sin-distancia-0001",
    }
    response = client.post("/api/lecturas", headers=device_headers, json=payload)

    assert response.status_code == 201
    assert response.json()["estado_fisico"] == "desconocido"
    assert response.json()["valor_distancia_cm"] is None
    assert client.get("/api/espacios/1").json()["estado_fisico"] == "desconocido"
