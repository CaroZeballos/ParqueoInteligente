from datetime import datetime, timezone


def send_sensor(client, device_headers, space_id: int, distance_cm: float | None, valid: bool, key: str):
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


def mark_all_five_free(client, device_headers, prefix="init"):
    for idx, space_id in enumerate((6, 7, 8, 9, 10)):
        res = send_sensor(client, device_headers, space_id, 40.0, True, f"{prefix}-free-{idx}")
        assert res.status_code == 201


def test_prueba_a_c_e_f_visitor_full_lifecycle(client, device_headers):
    mark_all_five_free(client, device_headers, "visit")

    # IR entrada
    ir_in = client.post(
        "/api/eventos-entrada",
        headers=device_headers,
        json={"clave_idempotencia": "ir-entrada-visitante-1"},
    )
    assert ir_in.status_code == 201

    # QR entrada
    entry = client.post(
        "/api/operacion/entrada/qr",
        json={"qr_texto": "PARKEOOO:1234-abc", "origen": "WEB_CAMARA"},
    )
    assert entry.status_code == 201
    entry_body = entry.json()
    assert entry_body["sesion"]["placa"] == "1234ABC"
    assert entry_body["sesion"]["estado"] == "BUSCANDO_ESTACIONAMIENTO"
    assert entry_body["orden_barrera"]["comando"] == "ABRIR_ENTRADA"

    # ESP32 #3 confirma apertura de entrada
    cmd_id = entry_body["orden_barrera"]["id"]
    pending = client.get("/api/operacion/barreras/comandos/pendientes", headers=device_headers)
    assert any(o["id"] == cmd_id for o in pending.json())
    conf_bar = client.post(
        f"/api/operacion/barreras/comandos/{cmd_id}/confirmar",
        headers=device_headers,
        json={"estado": "EJECUTADA", "detalle": "Servo entrada abierto"},
    )
    assert conf_bar.status_code == 200
    assert conf_bar.json()["estado"] == "EJECUTADA"

    # PRUEBA E: vehículo estaciona en P-08 (< 15 cm) -> asociación automática
    occ = send_sensor(client, device_headers, 8, 7.2, True, "p08-occupied-1")
    assert occ.status_code == 201
    state = client.get("/api/operacion/estado").json()
    assert state["total_habilitados"] == 5
    assert state["ocupados"] == 1
    assert state["libres"] == 4
    p8 = next(sp for sp in state["espacios_habilitados"] if sp["codigo"] == "P-08")
    assert p8["placa_asociada"] == "1234ABC"

    # PRUEBA F: vehículo abandona P-08 -> espacio vuelve a LIBRE
    freed = send_sensor(client, device_headers, 8, 45.0, True, "p08-freed-1")
    assert freed.status_code == 201
    state_after_leave = client.get("/api/operacion/estado").json()
    p8_after = next(sp for sp in state_after_leave["espacios_habilitados"] if sp["codigo"] == "P-08")
    assert p8_after["estado_fisico"] == "libre"

    # PRUEBA C: salida de visitante -> IR salida + QR salida -> pago pendiente -> confirmar pago -> abrir salida -> finalizar
    ir_out = client.post(
        "/api/operacion/eventos-salida",
        headers=device_headers,
        json={"clave_idempotencia": "ir-salida-visitante-1", "ir_detectado": True},
    )
    assert ir_out.status_code == 201

    exit_qr = client.post(
        "/api/operacion/salida/qr",
        json={"qr_texto": "1234ABC", "origen": "WEB_CAMARA"},
    )
    assert exit_qr.status_code == 200
    exit_body = exit_qr.json()
    assert exit_body["sesion"]["estado"] == "ESPERANDO_PAGO"
    assert exit_body["orden_barrera"] is None  # NO abre barrera sin pago confirmado
    pago_id = exit_body["sesion"]["pago"]["id"]
    assert exit_body["sesion"]["pago"]["estado"] == "PENDIENTE"
    assert exit_body["sesion"]["pago"]["monto_bs"] > 0

    # No permite abrir salida ni finalizar salida sin pago confirmado
    blocked_open = client.post(
        "/api/operacion/barreras/comandos",
        json={"comando": "ABRIR_SALIDA", "sesion_id": exit_body["sesion"]["id"]},
    )
    assert blocked_open.status_code == 409
    blocked_fin = client.post(f"/api/operacion/salida/finalizar/{exit_body['sesion']['id']}")
    assert blocked_fin.status_code == 409

    # Administrador confirma pago
    pay_conf = client.post(
        f"/api/operacion/pagos/{pago_id}/confirmar",
        json={"confirmado_por": "Admin Prueba"},
    )
    assert pay_conf.status_code == 200
    assert pay_conf.json()["sesion"]["estado"] == "SALIDA_AUTORIZADA"
    assert pay_conf.json()["orden_barrera"]["comando"] == "ABRIR_SALIDA"

    # No permite confirmar el mismo pago dos veces
    dup_pay = client.post(
        f"/api/operacion/pagos/{pago_id}/confirmar",
        json={"confirmado_por": "Admin Prueba"},
    )
    assert dup_pay.status_code == 409
    assert dup_pay.json()["error"]["code"] == "pago_ya_confirmado"

    # Finalizar salida
    fin = client.post(f"/api/operacion/salida/finalizar/{exit_body['sesion']['id']}")
    assert fin.status_code == 200
    assert fin.json()["estado"] == "FINALIZADA"

    # Ingresos del día actualizados
    final_state = client.get("/api/operacion/estado").json()
    assert final_state["ingresos_hoy_bs"] == exit_body["sesion"]["pago"]["monto_bs"]


def test_prueba_b_d_special_access_lifecycle(client, device_headers):
    mark_all_five_free(client, device_headers, "spec")

    add_sp = client.post(
        "/api/operacion/accesos-especiales",
        json={"placa": "ADM-999", "nombre_titular": "Laura Admin", "categoria": "administrador"},
    )
    assert add_sp.status_code == 201

    entry = client.post("/api/operacion/entrada/qr", json={"qr_texto": "adm999"})
    assert entry.status_code == 201
    assert entry.json()["sesion"]["tipo_usuario"] == "especial"

    send_sensor(client, device_headers, 9, 9.0, True, "p09-spec-occ")

    exit_qr = client.post("/api/operacion/salida/qr", json={"qr_texto": "ADM999"})
    assert exit_qr.status_code == 200
    body = exit_qr.json()
    assert body["sesion"]["estado"] == "SALIDA_AUTORIZADA"
    assert body["sesion"]["pago"]["estado"] == "EXENTO"
    assert body["sesion"]["pago"]["monto_bs"] == 0.0
    assert body["orden_barrera"]["comando"] == "ABRIR_SALIDA"


def test_multiple_searching_vehicles_require_manual_confirmation(client, device_headers):
    mark_all_five_free(client, device_headers, "multi")

    e1 = client.post("/api/operacion/entrada/qr", json={"qr_texto": "AAA111"}).json()
    e2 = client.post("/api/operacion/entrada/qr", json={"qr_texto": "BBB222"}).json()

    # Al ocuparse P-07 con dos autos buscando, NO asocia automáticamente
    send_sensor(client, device_headers, 7, 8.0, True, "p07-multi-occ")
    state = client.get("/api/operacion/estado").json()
    p7 = next(sp for sp in state["espacios_habilitados"] if sp["codigo"] == "P-07")
    assert p7["placa_asociada"] is None
    assert all(s["requiere_confirmacion_espacio"] for s in state["sesiones_activas"])

    # Confirmación explícita del administrador
    assign = client.post(
        f"/api/operacion/sesiones/{e2['sesion']['id']}/asignar-espacio",
        json={"espacio_id": 7},
    )
    assert assign.status_code == 200
    assert assign.json()["espacio_codigo"] == "P-07"
    assert assign.json()["asignacion_manual"] is True


def test_prueba_g_errors_and_safety_guards(client, device_headers):
    # Sin lecturas de sensores -> todos SIN LECTURA -> no autoriza ingreso
    no_space = client.post("/api/operacion/entrada/qr", json={"qr_texto": "ZZZ999"})
    assert no_space.status_code == 409
    assert no_space.json()["error"]["code"] == "sin_espacios_disponibles"

    # QR inválido
    bad_qr = client.post("/api/operacion/entrada/qr", json={"qr_texto": "!!"})
    assert bad_qr.status_code == 422
    assert bad_qr.json()["error"]["code"] == "qr_invalido"

    # Placa desconocida en salida
    unknown_exit = client.post("/api/operacion/salida/qr", json={"qr_texto": "NOEXISTE"})
    assert unknown_exit.status_code == 404

    # Simulación bloqueada en MODO REAL
    sim_blocked = client.post("/api/operacion/demo/sensor", json={"espacio_id": 7, "distancia_cm": 10.0, "lectura_valida": True})
    assert sim_blocked.status_code == 409

    # Activar solo 1 espacio libre (P-07) y probar entrada duplicada + límite de capacidad
    send_sensor(client, device_headers, 7, 30.0, True, "only-p07-free")
    ok_entry = client.post("/api/operacion/entrada/qr", json={"qr_texto": "CAR111"})
    assert ok_entry.status_code == 201

    dup_entry = client.post("/api/operacion/entrada/qr", json={"qr_texto": "CAR111"})
    assert dup_entry.status_code == 409
    assert dup_entry.json()["error"]["code"] == "sesion_duplicada"

    # Con 1 espacio libre ya reservado por CAR111 buscando, no permite segundo vehículo
    full = client.post("/api/operacion/entrada/qr", json={"qr_texto": "CAR222"})
    assert full.status_code == 409
    assert full.json()["error"]["code"] == "sin_espacios_disponibles"

    # Seguridad de cierre de barrera con IR activo en MODO REAL
    client.post("/api/eventos-entrada", headers=device_headers, json={"clave_idempotencia": "ir-safety-1"})
    unsafe_close = client.post("/api/operacion/barreras/comandos", json={"comando": "CERRAR_ENTRADA"})
    assert unsafe_close.status_code == 409
    assert unsafe_close.json()["error"]["code"] == "paso_no_seguro"

    # Cámara desconectada se refleja correctamente
    cam = client.post(
        "/api/operacion/camaras/estado",
        json={"codigo": "ENTRADA", "conectada": False, "ultimo_error": "USB desconectado"},
    )
    assert cam.status_code == 200
    assert cam.json()["conectada"] is False
    assert cam.json()["ultimo_error"] == "USB desconectado"

    # ESP32 #3 puede descartar órdenes previas al arranque con CANCELADA sin borrar historial
    stale_order = client.post("/api/operacion/barreras/comandos", json={"comando": "ABRIR_ENTRADA"}).json()
    cancel_res = client.post(
        f"/api/operacion/barreras/comandos/{stale_order['id']}/confirmar",
        headers=device_headers,
        json={"estado": "CANCELADA", "detalle": "Descartada al arrancar ESP32 #3"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["estado"] == "CANCELADA"

    # MODO DEMOSTRACIÓN habilita simulación claramente etiquetada
    client.patch("/api/operacion/configuracion", json={"modo_operacion": "DEMO"})
    sim_ok = client.post("/api/operacion/demo/sensor", json={"espacio_id": 8, "distancia_cm": 5.0, "lectura_valida": True})
    assert sim_ok.status_code == 200
    assert sim_ok.json()["modo"] == "DEMO"


def test_leaving_space_clears_free_spot_plate_and_allows_next_vehicle(client, device_headers):
    mark_all_five_free(client, device_headers, "reoccupy")

    first = client.post("/api/operacion/entrada/qr", json={"qr_texto": "OLD111"})
    assert first.status_code == 201
    send_sensor(client, device_headers, 7, 4.0, True, "p07-old-occ")

    # Vehículo 1 abandona P-07 antes de pasar por QR de salida -> P-07 libre sin placa
    send_sensor(client, device_headers, 7, 150.0, True, "p07-old-free")
    mid_state = client.get("/api/operacion/estado").json()
    p7_free = next(sp for sp in mid_state["espacios_habilitados"] if sp["codigo"] == "P-07")
    assert p7_free["estado_fisico"] == "libre"
    assert p7_free["placa_asociada"] is None

    # Vehículo 2 entra y ocupa P-07 -> P-07 debe asociarse al nuevo vehículo
    second = client.post("/api/operacion/entrada/qr", json={"qr_texto": "SKU819"})
    assert second.status_code == 201
    send_sensor(client, device_headers, 7, 2.7, True, "p07-new-occ")
    final_state = client.get("/api/operacion/estado").json()
    p7_new = next(sp for sp in final_state["espacios_habilitados"] if sp["codigo"] == "P-07")
    assert p7_new["estado_fisico"] == "ocupado"
    assert p7_new["placa_asociada"] == "SKU819"


def test_transient_blip_via_unknown_rebinds_to_actual_occupied_spot(client, device_headers):
    mark_all_five_free(client, device_headers, "rebind")

    entry = client.post("/api/operacion/entrada/qr", json={"qr_texto": "TRW139"})
    assert entry.status_code == 201

    # Falsa lectura momentánea en P-06 seguida de lectura inválida y luego libre
    send_sensor(client, device_headers, 6, 3.3, True, "p06-blip-1")
    send_sensor(client, device_headers, 6, None, False, "p06-unknown-2")
    # El vehículo se estaciona realmente en P-08 mientras P-06 aún se recupera
    send_sensor(client, device_headers, 8, 6.6, True, "p08-real-1")
    send_sensor(client, device_headers, 6, 152.9, True, "p06-free-3")
    # Siguiente lectura periódica de P-08 ocupado debe vincular TRW139 a P-08
    send_sensor(client, device_headers, 8, 6.6, True, "p08-real-2")

    state = client.get("/api/operacion/estado").json()
    p6 = next(sp for sp in state["espacios_habilitados"] if sp["codigo"] == "P-06")
    p8 = next(sp for sp in state["espacios_habilitados"] if sp["codigo"] == "P-08")
    assert p6["estado_fisico"] == "libre"
    assert p6["placa_asociada"] is None
    assert p8["estado_fisico"] == "ocupado"
    assert p8["placa_asociada"] == "TRW139"
