from datetime import datetime, timezone


def _login_headers(client, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"correo": email, "password": password})
    assert res.status_code == 200
    token = res.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _enable_free_space(client, device_headers, space_id: int = 7, key: str = "u-free-1"):
    res = client.post(
        "/api/lecturas",
        headers=device_headers,
        json={
            "id_espacio": space_id,
            "valor_distancia_cm": 35.0,
            "lectura_valida": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "clave_idempotencia": key,
        },
    )
    assert res.status_code == 201


def test_list_users(client):
    response = client.get("/api/usuarios")

    assert response.status_code == 200
    users = response.json()
    assert len(users) == 2
    assert users[0]["correo"] == "admin@parkiot.com"
    assert users[0]["rol"] == "Administrador"
    assert users[1]["correo"] == "usuario@parkiot.com"
    assert users[1]["rol"] == "Usuario"
    assert users[1]["activo"] is True


def test_admin_user_and_plates_crud_search_and_qr_special_access(client, device_headers):
    admin_headers = _login_headers(client, "admin@parkiot.com", "Admin123!")

    # 1 y 2. Administrador registra usuario con varias placas normalizadas
    create_res = client.post(
        "/api/usuarios",
        headers=admin_headers,
        json={
            "nombre": "María Pérez",
            "correo": "maria.perez@parkeooo.com",
            "telefono": "70011223",
            "tipo_usuario": "PERSONAL_AUTORIZADO",
            "activo": True,
            "placas": ["1234-abc", " 5678 xyz "],
        },
    )
    assert create_res.status_code == 201
    maria = create_res.json()
    assert maria["nombre"] == "María Pérez"
    assert maria["acceso_especial"] is True
    assert sorted(p["placa"] for p in maria["placas"]) == ["1234ABC", "5678XYZ"]

    # Agregar una tercera placa
    add_plate = client.post(
        f"/api/usuarios/{maria['id']}/placas",
        headers=admin_headers,
        json={"placa": "9012qrs"},
    )
    assert add_plate.status_code == 201
    assert add_plate.json()["placa"] == "9012QRS"
    assert add_plate.json()["acceso_especial"] is True

    # Buscar por nombre y por placa
    by_name = client.get("/api/usuarios?q=Mar%C3%ADa").json()
    assert any(u["id"] == maria["id"] for u in by_name)
    by_plate = client.get("/api/usuarios?q=5678xyz").json()
    assert len(by_plate) == 1 and by_plate[0]["id"] == maria["id"]

    # 6. No se permiten placas duplicadas (ni en mismo usuario ni en otro)
    dup_same = client.post(
        f"/api/usuarios/{maria['id']}/placas",
        headers=admin_headers,
        json={"placa": "1234 abc"},
    )
    assert dup_same.status_code == 409
    assert dup_same.json()["error"]["code"] == "placa_duplicada"

    other_user = client.post(
        "/api/usuarios",
        headers=admin_headers,
        json={"nombre": "Carlos Visitante", "tipo_usuario": "VISITANTE", "placas": ["VIS111"]},
    )
    assert other_user.status_code == 201
    carlos = other_user.json()
    assert carlos["acceso_especial"] is False

    dup_other = client.post(
        f"/api/usuarios/{carlos['id']}/placas",
        headers=admin_headers,
        json={"placa": "5678XYZ"},
    )
    assert dup_other.status_code == 409

    # 8. Al leer QR de placa autorizada (5678XYZ), reconoce propietario y exenta pago
    _enable_free_space(client, device_headers, 7, "sp7-free-1")
    _enable_free_space(client, device_headers, 8, "sp8-free-1")
    qr_in = client.post("/api/operacion/entrada/qr", json={"qr_texto": "5678xyz"})
    assert qr_in.status_code == 201
    assert qr_in.json()["sesion"]["tipo_usuario"] == "especial"
    assert qr_in.json()["sesion"]["propietario_nombre"] == "María Pérez"

    qr_out = client.post("/api/operacion/salida/qr", json={"qr_texto": "5678XYZ"})
    assert qr_out.status_code == 200
    assert qr_out.json()["sesion"]["pago"]["estado"] == "EXENTO"
    assert qr_out.json()["sesion"]["pago"]["monto_bs"] == 0.0
    assert qr_out.json()["orden_barrera"]["comando"] == "ABRIR_SALIDA"
    client.post(f"/api/operacion/salida/finalizar/{qr_in.json()['sesion']['id']}")

    # 9. Visitante registrado (VIS111) SÍ genera cobro pendiente
    _enable_free_space(client, device_headers, 7, "sp7-free-2")
    vis_in = client.post("/api/operacion/entrada/qr", json={"qr_texto": "VIS111"})
    assert vis_in.status_code == 201
    assert vis_in.json()["sesion"]["tipo_usuario"] == "visitante"
    assert vis_in.json()["sesion"]["propietario_nombre"] == "Carlos Visitante"

    vis_out = client.post("/api/operacion/salida/qr", json={"qr_texto": "VIS111"})
    assert vis_out.status_code == 200
    assert vis_out.json()["sesion"]["estado"] == "ESPERANDO_PAGO"
    assert vis_out.json()["sesion"]["pago"]["estado"] == "PENDIENTE"
    assert vis_out.json()["sesion"]["pago"]["monto_bs"] > 0

    # 4 y 5. Editar usuario, modificar placa y desactivar placa / usuario
    plate_9012 = add_plate.json()["id"]
    mod_plate = client.patch(
        f"/api/usuarios/{maria['id']}/placas/{plate_9012}",
        headers=admin_headers,
        json={"placa": "9012TTT"},
    )
    assert mod_plate.status_code == 200
    assert mod_plate.json()["placa"] == "9012TTT"

    deact_plate = client.delete(
        f"/api/usuarios/{maria['id']}/placas/{plate_9012}",
        headers=admin_headers,
    )
    assert deact_plate.status_code == 200
    assert deact_plate.json()["activo"] is False
    assert deact_plate.json()["acceso_especial"] is False

    # Si el usuario autorizado se desactiva, sus demás placas (1234ABC) dejan de dar acceso especial
    deact_user = client.post(f"/api/usuarios/{maria['id']}/desactivar", headers=admin_headers)
    assert deact_user.status_code == 200
    assert deact_user.json()["activo"] is False
    assert deact_user.json()["acceso_especial"] is False

    _enable_free_space(client, device_headers, 8, "sp8-free-2")
    in_after_deact = client.post("/api/operacion/entrada/qr", json={"qr_texto": "1234ABC"})
    assert in_after_deact.status_code == 201
    assert in_after_deact.json()["sesion"]["tipo_usuario"] == "visitante"


def test_non_admin_and_unauthenticated_cannot_modify_users_or_plates(client):
    # Sin token -> 401
    no_auth = client.post(
        "/api/usuarios",
        json={"nombre": "Intento Anónimo", "tipo_usuario": "VISITANTE", "placas": ["ANON123"]},
    )
    assert no_auth.status_code == 401

    # Usuario normal -> 403
    user_headers = _login_headers(client, "usuario@parkiot.com", "Usuario123!")
    forb = client.post(
        "/api/usuarios",
        headers=user_headers,
        json={"nombre": "Intento Usuario", "tipo_usuario": "PERSONAL_AUTORIZADO", "placas": ["USR123"]},
    )
    assert forb.status_code == 403
    assert forb.json()["error"]["code"] == "solo_administradores"
