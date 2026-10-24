def test_admin_login(client):
    response = client.post(
        "/api/auth/login",
        json={"correo": "admin@parkiot.com", "password": "Admin123!"},
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "administrador"


def test_user_login(client):
    response = client.post(
        "/api/auth/login",
        json={"correo": "usuario@parkiot.com", "password": "Usuario123!"},
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "usuario"


def test_invalid_login(client):
    response = client.post(
        "/api/auth/login",
        json={"correo": "admin@parkiot.com", "password": "incorrecta"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "credenciales_invalidas"


def test_user_registration_and_login(client):
    registration = client.post(
        "/api/auth/registro",
        json={
            "nombre": "Laura Prueba",
            "correo": "laura.prueba@example.com",
            "password": "Segura123!",
        },
    )

    assert registration.status_code == 201
    assert registration.json() == {
        "email": "laura.prueba@example.com",
        "nombre": "Laura Prueba",
        "rol": "usuario",
    }

    login = client.post(
        "/api/auth/login",
        json={"correo": "laura.prueba@example.com", "password": "Segura123!"},
    )
    assert login.status_code == 200
    assert login.json()["rol"] == "usuario"


def test_registration_rejects_duplicate_email(client):
    response = client.post(
        "/api/auth/registro",
        json={
            "nombre": "Otro usuario",
            "correo": "admin@parkiot.com",
            "password": "Segura123!",
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "correo_registrado"


def test_registration_rejects_short_password(client):
    response = client.post(
        "/api/auth/registro",
        json={"nombre": "Laura", "correo": "nueva@example.com", "password": "123"},
    )

    assert response.status_code == 422
