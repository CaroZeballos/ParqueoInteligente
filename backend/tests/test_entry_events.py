from datetime import datetime, timezone

from sqlalchemy import func, select

from app.models.entry_event import EntryEvent


def event_payload(key: str = "evento-entrada-0001") -> dict:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "clave_idempotencia": key,
    }


def test_authorized_device_can_register_entry_event(client, device_headers):
    response = client.post(
        "/api/eventos-entrada",
        headers=device_headers,
        json=event_payload(),
    )

    assert response.status_code == 201
    assert response.json()["duplicado"] is False


def test_unauthorized_device_cannot_register_entry_event(client):
    response = client.post(
        "/api/eventos-entrada",
        headers={"X-Device-ID": "desconocido", "X-Device-Key": "incorrecta"},
        json=event_payload(),
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "dispositivo_no_autorizado"


def test_entry_event_is_persisted(client, device_headers, db_session):
    response = client.post(
        "/api/eventos-entrada",
        headers=device_headers,
        json=event_payload(),
    )

    persisted = db_session.get(EntryEvent, response.json()["id"])
    assert persisted is not None
    assert persisted.idempotency_key == "evento-entrada-0001"


def test_statistics_count_today_events(client, device_headers):
    for index in range(3):
        response = client.post(
            "/api/eventos-entrada",
            headers=device_headers,
            json=event_payload(f"evento-estadistica-{index:04d}"),
        )
        assert response.status_code == 201

    response = client.get("/api/estadisticas")

    assert response.status_code == 200
    assert response.json() == {"vehiculos_hoy": 3}


def test_entry_event_is_idempotent(client, device_headers, db_session):
    payload = event_payload("evento-idempotente-0001")
    first = client.post("/api/eventos-entrada", headers=device_headers, json=payload)
    second = client.post("/api/eventos-entrada", headers=device_headers, json=payload)

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["duplicado"] is True
    assert second.json()["id"] == first.json()["id"]
    assert db_session.scalar(select(func.count(EntryEvent.id))) == 1
