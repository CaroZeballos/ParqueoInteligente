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
