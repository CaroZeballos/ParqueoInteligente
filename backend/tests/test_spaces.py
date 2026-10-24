def test_list_spaces(client):
    response = client.get("/api/espacios")

    assert response.status_code == 200
    spaces = response.json()
    assert len(spaces) == 5
    assert [space["sensor_instalado"] for space in spaces] == [True, True, False, False, False]
    assert (spaces[0]["numero_sensor_fisico"], spaces[0]["trig_gpio"], spaces[0]["echo_gpio"]) == (2, 19, 18)
    assert (spaces[1]["numero_sensor_fisico"], spaces[1]["trig_gpio"], spaces[1]["echo_gpio"]) == (1, 16, 17)
    assert (spaces[0]["led_rojo_gpio"], spaces[0]["led_verde_gpio"]) == (22, 21)
    assert (spaces[1]["led_rojo_gpio"], spaces[1]["led_verde_gpio"]) == (33, 32)
    assert [space["umbral_ocupado_cm"] for space in spaces[:2]] == [50.0, 50.0]
    assert all(space["estado_fisico"] == "desconocido" for space in spaces)


def test_get_nonexistent_space(client):
    response = client.get("/api/espacios/999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "espacio_no_encontrado"
