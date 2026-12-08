from datetime import datetime, timezone


def test_valid_reading(client, device_headers, valid_reading_payload):
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 201
    body = response.json()
    assert body["duplicada"] is False
    assert body["estado_fisico"] == "ocupado"
    assert body["valor_distancia_cm"] == 8.5

    space = client.get("/api/espacios/7").json()
    assert space["estado_fisico"] == "ocupado"
    assert space["lectura_vigente"] is True


def test_distance_at_threshold_is_free(client, device_headers, valid_reading_payload):
    valid_reading_payload["valor_distancia_cm"] = 15.0
    valid_reading_payload["clave_idempotencia"] = "lectura-en-umbral-0001"
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 201
    assert response.json()["estado_fisico"] == "libre"


def test_distance_below_threshold_is_occupied(client, device_headers, valid_reading_payload):
    valid_reading_payload["valor_distancia_cm"] = 14.9
    valid_reading_payload["clave_idempotencia"] = "lectura-bajo-umbral-0001"
    response = client.post("/api/lecturas", headers=device_headers, json=valid_reading_payload)

    assert response.status_code == 201
    assert response.json()["estado_fisico"] == "ocupado"


def test_disabled_space_p01_rejects_reading(client, device_headers, valid_reading_payload):
    disabled = {**valid_reading_payload, "id_espacio": 1, "clave_idempotencia": "lectura-p01-disabled"}
    response = client.post("/api/lecturas", headers=device_headers, json=disabled)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "sensor_no_instalado"


def test_readings_for_p06_p07_and_p10(client, device_headers, valid_reading_payload):
    p6 = {
        **valid_reading_payload,
        "id_espacio": 6,
        "valor_distancia_cm": 9.0,
        "clave_idempotencia": "lectura-p06-0001",
    }
    p7 = {
        **valid_reading_payload,
        "id_espacio": 7,
        "valor_distancia_cm": 8.0,
        "clave_idempotencia": "lectura-p07-0001",
    }
    p10 = {
        **valid_reading_payload,
        "id_espacio": 10,
        "valor_distancia_cm": 12.0,
        "clave_idempotencia": "lectura-p10-0001",
    }

    r6 = client.post("/api/lecturas", headers=device_headers, json=p6)
    r7 = client.post("/api/lecturas", headers=device_headers, json=p7)
    r10 = client.post("/api/lecturas", headers=device_headers, json=p10)

    assert r6.status_code == 201
    assert r6.json()["estado_fisico"] == "ocupado"
    assert r7.status_code == 201
    assert r7.json()["estado_fisico"] == "ocupado"
    assert r10.status_code == 201
    assert r10.json()["estado_fisico"] == "ocupado"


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
        "id_espacio": 7,
        "valor_distancia_cm": None,
        "lectura_valida": False,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "clave_idempotencia": "lectura-sin-distancia-0001",
    }
    response = client.post("/api/lecturas", headers=device_headers, json=payload)

    assert response.status_code == 201
    assert response.json()["estado_fisico"] == "desconocido"
    assert response.json()["valor_distancia_cm"] is None
    assert client.get("/api/espacios/7").json()["estado_fisico"] == "desconocido"


def test_reused_key_with_newer_timestamp_after_cold_reboot_is_accepted(client, device_headers):
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    old_payload = {
        "id_espacio": 7,
        "valor_distancia_cm": 50.0,
        "lectura_valida": True,
        "timestamp": (now - timedelta(minutes=2)).isoformat(),
        "clave_idempotencia": "8c4f003cf258-635-7-1",
    }
    first = client.post("/api/lecturas", headers=device_headers, json=old_payload)
    assert first.status_code == 201
    assert first.json()["duplicada"] is False

    new_payload = {
        "id_espacio": 7,
        "valor_distancia_cm": 7.5,
        "lectura_valida": True,
        "timestamp": now.isoformat(),
        "clave_idempotencia": "8c4f003cf258-635-7-1",
    }
    second = client.post("/api/lecturas", headers=device_headers, json=new_payload)
    assert second.status_code == 201
    assert second.json()["duplicada"] is False
    assert second.json()["estado_fisico"] == "ocupado"
    assert client.get("/api/espacios/7").json()["estado_fisico"] == "ocupado"
