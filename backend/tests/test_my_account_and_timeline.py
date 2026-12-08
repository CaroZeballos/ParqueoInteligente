from datetime import datetime, timezone


def _send_sensor(client, device_headers, space_id: int, distance_cm: float | None, valid: bool, key: str):
    return client.post(
        "/api/lecturas",
        headers=device_headers,
        json={
            "id_espacio": space_id,
            "valor_distancia_cm": distance_cm,
            "lectura_valida": valid,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "clave_idempotencia": key,
        },
    )


def test_today_hourly_occupancy_timeline_returns_peak_and_points(client, device_headers):
    for idx, space_id in enumerate((6, 7, 8, 9, 10)):
        res = _send_sensor(client, device_headers, space_id, 40.0, True, f"tl-free-{idx}")
        assert res.status_code == 201

    entry_res = client.post("/api/operacion/entrada/qr", json={"qr_texto": "TML111"})
    assert entry_res.status_code == 201
    occ_res = _send_sensor(client, device_headers, 7, 6.0, True, "tl-occ-p7")
    assert occ_res.status_code == 201

    resp = client.get("/api/operacion/ocupacion-hoy")
    assert resp.status_code == 200
    body = resp.json()
    assert body["capacidad_total"] == 5
    assert len(body["puntos"]) >= 1
    assert body["hora_pico"] is not None
    assert body["hora_pico"]["ocupados_max"] >= 1
    assert body["hora_pico"]["ingresos"] >= 1
    assert body["hora_pico"]["ocupacion_pct"] >= 20


def test_non_admin_user_self_service_account_plates_and_sessions(client, device_headers):
    for idx, space_id in enumerate((6, 7, 8, 9, 10)):
        assert _send_sensor(client, device_headers, space_id, 45.0, True, f"usr-free-{idx}").status_code == 201

    # Registrar usuario normal (no administrador) e iniciar sesión
    reg = client.post(
        "/api/auth/registro",
        json={
            "nombre": "Conductor Prueba",
            "correo": "conductor@parkiot.com",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"correo": "conductor@parkiot.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["token"]
    assert login.json()["rol"] == "usuario"
    headers = {"Authorization": f"Bearer {token}"}

    # Consultar resumen inicial vacío
    summary_0 = client.get("/api/mi-cuenta/resumen", headers=headers)
    assert summary_0.status_code == 200
    assert summary_0.json()["puede_editar"] is True
    assert summary_0.json()["placas"] == []

    # Registrar placa propia
    add_plate = client.post("/api/mi-cuenta/placas", headers=headers, json={"placa": "usr-456"})
    assert add_plate.status_code == 201
    assert add_plate.json()["placa"] == "USR456"
    plate_id = add_plate.json()["id"]

    # Crear sesión de otro vehículo y una del usuario
    assert client.post("/api/operacion/entrada/qr", json={"qr_texto": "OTRO999"}).status_code == 201
    assert _send_sensor(client, device_headers, 6, 6.0, True, "usr-occ-other").status_code == 201
    assert client.post("/api/operacion/entrada/qr", json={"qr_texto": "USR456"}).status_code == 201
    assert _send_sensor(client, device_headers, 8, 5.5, True, "usr-occ-own").status_code == 201

    summary_1 = client.get("/api/mi-cuenta/resumen", headers=headers)
    assert summary_1.status_code == 200
    data = summary_1.json()
    assert len(data["sesiones_activas"]) == 1
    assert data["sesiones_activas"][0]["placa"] == "USR456"
    assert data["sesiones_activas"][0]["espacio_codigo"] == "P-08"
    assert data["sesiones_activas"][0]["monto_estimado_bs"] >= 0
    # Nunca filtra sesiones de otros conductores
    assert all(s["placa"] == "USR456" for s in data["sesiones_recientes"])

    # Editar perfil personal
    upd = client.patch(
        "/api/mi-cuenta/perfil",
        headers=headers,
        json={"nombre": "Conductor Actualizado", "telefono": "70012345"},
    )
    assert upd.status_code == 200
    assert upd.json()["nombre"] == "Conductor Actualizado"
    assert upd.json()["telefono"] == "70012345"

    # Desactivar placa propia
    deact = client.delete(f"/api/mi-cuenta/placas/{plate_id}", headers=headers)
    assert deact.status_code == 200
    assert deact.json()["activo"] is False

    # No autorizado si no hay token
    assert client.get("/api/mi-cuenta/resumen").status_code == 401
