def test_list_spaces(client):
    response = client.get("/api/espacios")

    assert response.status_code == 200
    spaces = response.json()
    assert len(spaces) == 10
    assert [space["codigo"] for space in spaces] == [f"P-{i:02d}" for i in range(1, 11)]
    assert [space["sensor_instalado"] for space in spaces] == [False] * 5 + [True] * 5
    assert (spaces[5]["numero_sensor_fisico"], spaces[5]["trig_gpio"], spaces[5]["echo_gpio"]) == (6, 25, 27)
    assert (spaces[6]["numero_sensor_fisico"], spaces[6]["trig_gpio"], spaces[6]["echo_gpio"]) == (7, 16, 34)
    assert (spaces[9]["numero_sensor_fisico"], spaces[9]["trig_gpio"], spaces[9]["echo_gpio"]) == (10, 22, 33)
    assert [space["umbral_ocupado_cm"] for space in spaces[5:]] == [15.0] * 5
    assert all(space["estado_fisico"] == "desconocido" for space in spaces)


def test_get_nonexistent_space(client):
    response = client.get("/api/espacios/999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "espacio_no_encontrado"
